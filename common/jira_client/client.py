import re

from jira import JIRA
from jira.exceptions import JIRAError

from common.jira_client.consts import JIRA_CLOUD_URL, JIRA_DEFAULT_MAX_RESULTS
from common.jira_client.exceptions import JiraClientException
from common.jira_client.models import JiraComment, JiraIssue, JiraIssueFields


class JiraClient:
    """Synchronous wrapper around the jira package for Jira Cloud.

    Authenticates via basic auth (email + API token), which is the required
    method for Jira Cloud API tokens (tokens starting with ATATT...).
    """

    def __init__(self, subdomain: str, email: str, api_token: str):
        server = JIRA_CLOUD_URL.format(subdomain=subdomain)
        try:
            self._jira = JIRA(server=server, basic_auth=(email, api_token))
        except JIRAError as e:
            raise JiraClientException(f"Failed to connect to Jira: {e.text}", original_exception=e)

    @staticmethod
    def _to_issue(issue) -> JiraIssue:
        return JiraIssue(
            key=issue.key,
            id=issue.id,
            fields=JiraIssueFields(
                summary=issue.fields.summary,
                status=issue.fields.status.name if issue.fields.status else None,
                issue_type=issue.fields.issuetype.name if issue.fields.issuetype else None,
                priority=issue.fields.priority.name if issue.fields.priority else None,
                assignee=issue.fields.assignee.displayName if issue.fields.assignee else None,
                labels=list(issue.fields.labels or []),
                description=str(issue.fields.description or ""),
            ),
        )

    @staticmethod
    def _normalise_jql(jql: str | None) -> str:
        """Convert a bare issue key (e.g. 'SCRUM-5') to valid JQL."""
        if jql and re.match(r"^[A-Z][A-Z0-9_]*-\d+$", jql.strip()):
            return f'key = "{jql.strip()}"'
        return jql or "order by created DESC"

    def list_issues(
        self, jql: str | None = None, max_results: int = JIRA_DEFAULT_MAX_RESULTS, fields: list[str] | None = None
    ) -> list[JiraIssue]:
        try:
            query = self._normalise_jql(jql)
            issues = self._jira.search_issues(
                query, maxResults=max_results, fields=",".join(fields) if fields else None
            )
            return [self._to_issue(i) for i in issues]
        except JIRAError as e:
            raise JiraClientException(f"Failed to list issues: {e.text}", original_exception=e)

    def get_issue(self, issue_key: str) -> JiraIssue:
        try:
            issue = self._jira.issue(issue_key)
            return self._to_issue(issue)
        except JIRAError as e:
            raise JiraClientException(f"Failed to get issue {issue_key}: {e.text}", original_exception=e)

    def create_issue(
        self,
        project_key: str,
        summary: str,
        description: str,
        issue_type: str,
        labels: list[str] | None = None,
        assignee: str | None = None,
        extra_fields: dict | None = None,
    ) -> JiraIssue:
        try:
            fields: dict = {
                "project": {"key": project_key},
                "summary": summary,
                "description": description,
                "issuetype": {"name": issue_type},
            }
            if labels:
                fields["labels"] = labels
            if assignee:
                fields["assignee"] = {"name": assignee}
            if extra_fields:
                fields.update(extra_fields)

            issue = self._jira.create_issue(fields=fields)
            return self._to_issue(issue)
        except JIRAError as e:
            raise JiraClientException(f"Failed to create issue: {e.text}", original_exception=e)

    def add_comment(self, issue_key: str, body: str) -> JiraComment:
        try:
            comment = self._jira.add_comment(issue_key, body)
            return JiraComment(
                id=comment.id,
                body=comment.body,
                author=comment.author.displayName if comment.author else None,
                created=str(comment.created) if comment.created else None,
            )
        except JIRAError as e:
            raise JiraClientException(f"Failed to add comment to {issue_key}: {e.text}", original_exception=e)

    def update_issue(self, issue_key: str, fields: dict) -> JiraIssue:
        """Update issue fields. Accepts a dict of Jira field names to new values."""
        try:
            issue = self._jira.issue(issue_key)
            issue.update(fields=fields)
            return self._to_issue(self._jira.issue(issue_key))
        except JIRAError as e:
            raise JiraClientException(f"Failed to update issue {issue_key}: {e.text}", original_exception=e)
