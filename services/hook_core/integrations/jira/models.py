from pydantic import BaseModel

from common.jira_client.consts import JIRA_DEFAULT_ISSUE_TYPE


class CreateIssueRequest(BaseModel):
    project_key: str
    summary: str
    description: str
    issue_type: str = JIRA_DEFAULT_ISSUE_TYPE
    labels: list[str] | None = None
    assignee: str | None = None
    extra_fields: dict | None = None


class AddCommentRequest(BaseModel):
    body: str


class UpdateIssueRequest(BaseModel):
    fields: dict
