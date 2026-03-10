"""Tests for JiraClient."""

from unittest.mock import MagicMock, patch

import pytest

from common.jira_client.exceptions import JiraClientException
from common.jira_client.models import JiraComment, JiraIssue, JiraIssueFields


def _make_mock_issue(key="PROJ-1", id="10001", summary="Test issue", status="To Do", issue_type="Task", labels=None):
    issue = MagicMock()
    issue.key = key
    issue.id = id
    issue.fields.summary = summary
    issue.fields.status.name = status
    issue.fields.issuetype.name = issue_type
    issue.fields.priority = None
    issue.fields.assignee = None
    issue.fields.labels = labels or []
    issue.fields.description = ""
    return issue


@pytest.fixture
def mock_jira_client():
    """Return a JiraClient with the underlying JIRA instance mocked."""
    with patch("common.jira_client.client.JIRA") as mock_jira_cls:
        mock_jira_cls.return_value = MagicMock()
        from common.jira_client.client import JiraClient

        client = JiraClient(subdomain="test", email="user@test.com", api_token="tok")
        yield client, client._jira


class TestJiraClientModels:
    def test_jira_issue(self):
        issue = JiraIssue(key="PROJ-1", id="10001", fields=JiraIssueFields(summary="Test", status="To Do"))
        assert issue.key == "PROJ-1"
        assert issue.fields.status == "To Do"

    def test_jira_comment(self):
        comment = JiraComment(id="1", body="Hello", author="Jane")
        assert comment.author == "Jane"


class TestJiraClientListIssues:
    def test_list_issues(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.search_issues.return_value = [
            _make_mock_issue("PROJ-1"),
            _make_mock_issue("PROJ-2", id="10002", summary="Another"),
        ]

        result = client.list_issues()
        assert len(result) == 2
        assert result[0].key == "PROJ-1"
        mock_jira.search_issues.assert_called_once_with("order by created DESC", maxResults=50, fields=None)

    def test_list_issues_with_jql(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.search_issues.return_value = [_make_mock_issue()]

        client.list_issues(jql="project = PROJ", max_results=10)
        mock_jira.search_issues.assert_called_once_with("project = PROJ", maxResults=10, fields=None)

    def test_list_issues_bare_issue_key_converted_to_jql(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.search_issues.return_value = [_make_mock_issue("SCRUM-5")]

        client.list_issues(jql="SCRUM-5")
        mock_jira.search_issues.assert_called_once_with('key = "SCRUM-5"', maxResults=50, fields=None)

    def test_list_issues_error(self, mock_jira_client):
        from jira.exceptions import JIRAError

        client, mock_jira = mock_jira_client
        err = JIRAError(text="Unauthorized")
        mock_jira.search_issues.side_effect = err

        with pytest.raises(JiraClientException) as exc_info:
            client.list_issues()
        assert "Failed to list issues" in str(exc_info.value)
        assert exc_info.value.status_code == 502


class TestJiraClientGetIssue:
    def test_get_issue(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.issue.return_value = _make_mock_issue("PROJ-5", summary="Find me")

        result = client.get_issue("PROJ-5")
        assert result.key == "PROJ-5"
        assert result.fields.summary == "Find me"

    def test_get_issue_error(self, mock_jira_client):
        from jira.exceptions import JIRAError

        client, mock_jira = mock_jira_client
        mock_jira.issue.side_effect = JIRAError(text="Not Found")

        with pytest.raises(JiraClientException) as exc_info:
            client.get_issue("PROJ-999")
        assert "PROJ-999" in str(exc_info.value)


class TestJiraClientCreateIssue:
    def test_create_issue(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.create_issue.return_value = _make_mock_issue("PROJ-10", summary="New task")

        result = client.create_issue(
            project_key="PROJ", summary="New task", description="Details here", issue_type="Task"
        )
        assert result.key == "PROJ-10"
        call_fields = mock_jira.create_issue.call_args.kwargs["fields"]
        assert call_fields["project"] == {"key": "PROJ"}
        assert call_fields["summary"] == "New task"

    def test_create_issue_with_labels(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.create_issue.return_value = _make_mock_issue(labels=["urgent"])

        client.create_issue(
            project_key="PROJ", summary="Urgent", description="Fix now", issue_type="Bug", labels=["urgent"]
        )
        call_fields = mock_jira.create_issue.call_args.kwargs["fields"]
        assert call_fields["labels"] == ["urgent"]

    def test_create_issue_with_extra_fields(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_jira.create_issue.return_value = _make_mock_issue()

        client.create_issue(
            project_key="PROJ",
            summary="Story",
            description="Desc",
            issue_type="Story",
            extra_fields={"customfield_10016": 5, "priority": {"name": "High"}},
        )
        call_fields = mock_jira.create_issue.call_args.kwargs["fields"]
        assert call_fields["customfield_10016"] == 5
        assert call_fields["priority"] == {"name": "High"}

    def test_create_issue_error(self, mock_jira_client):
        from jira.exceptions import JIRAError

        client, mock_jira = mock_jira_client
        mock_jira.create_issue.side_effect = JIRAError(text="Bad Request")

        with pytest.raises(JiraClientException) as exc_info:
            client.create_issue("PROJ", "Sum", "Desc", "Task")
        assert "Failed to create issue" in str(exc_info.value)


class TestJiraClientAddComment:
    def test_add_comment(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_comment = MagicMock()
        mock_comment.id = "100"
        mock_comment.body = "Hello there"
        mock_comment.author.displayName = "Jane"
        mock_comment.created = "2024-01-01T00:00:00"
        mock_jira.add_comment.return_value = mock_comment

        result = client.add_comment("PROJ-1", "Hello there")
        assert result.id == "100"
        assert result.body == "Hello there"
        assert result.author == "Jane"

    def test_add_comment_error(self, mock_jira_client):
        from jira.exceptions import JIRAError

        client, mock_jira = mock_jira_client
        mock_jira.add_comment.side_effect = JIRAError(text="Not Found")

        with pytest.raises(JiraClientException) as exc_info:
            client.add_comment("PROJ-1", "Hi")
        assert "PROJ-1" in str(exc_info.value)


class TestJiraClientUpdateIssue:
    def test_update_issue(self, mock_jira_client):
        client, mock_jira = mock_jira_client
        mock_issue = _make_mock_issue(summary="Updated")
        mock_jira.issue.return_value = mock_issue

        result = client.update_issue("PROJ-1", {"summary": "Updated"})
        mock_issue.update.assert_called_once_with(fields={"summary": "Updated"})
        assert result.fields.summary == "Updated"

    def test_update_issue_error(self, mock_jira_client):
        from jira.exceptions import JIRAError

        client, mock_jira = mock_jira_client
        mock_issue = _make_mock_issue()
        mock_jira.issue.return_value = mock_issue
        mock_issue.update.side_effect = JIRAError(text="Permission denied")

        with pytest.raises(JiraClientException) as exc_info:
            client.update_issue("PROJ-1", {"summary": "x"})
        assert "PROJ-1" in str(exc_info.value)


class TestJiraClientException:
    def test_exception(self):
        err = JiraClientException("Jira failed")
        assert err.status_code == 502
        assert err.error_code == "JIRA_ERROR"
