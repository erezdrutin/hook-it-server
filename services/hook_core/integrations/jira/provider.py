from common.jira_client.client import JiraClient
from common.jira_client.consts import JIRA_DEFAULT_MAX_RESULTS
from common.jira_client.models import JiraComment, JiraIssue


class JiraProvider:
    def __init__(self, subdomain: str, email: str, api_token: str):
        self.client = JiraClient(subdomain=subdomain, email=email, api_token=api_token)

    def list_issues(self, jql: str | None = None, max_results: int = JIRA_DEFAULT_MAX_RESULTS) -> list[JiraIssue]:
        return self.client.list_issues(jql=jql, max_results=max_results)

    def get_issue(self, issue_key: str) -> JiraIssue:
        return self.client.get_issue(issue_key)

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
        return self.client.create_issue(
            project_key=project_key,
            summary=summary,
            description=description,
            issue_type=issue_type,
            labels=labels,
            assignee=assignee,
            extra_fields=extra_fields,
        )

    def add_comment(self, issue_key: str, body: str) -> JiraComment:
        return self.client.add_comment(issue_key=issue_key, body=body)

    def update_issue(self, issue_key: str, fields: dict) -> JiraIssue:
        return self.client.update_issue(issue_key=issue_key, fields=fields)
