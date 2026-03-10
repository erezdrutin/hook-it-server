from pydantic import BaseModel


class JiraIssueFields(BaseModel):
    summary: str
    status: str | None = None
    issue_type: str | None = None
    priority: str | None = None
    assignee: str | None = None
    labels: list[str] = []
    description: str | None = None


class JiraIssue(BaseModel):
    key: str
    id: str
    fields: JiraIssueFields


class JiraComment(BaseModel):
    id: str
    body: str
    author: str | None = None
    created: str | None = None
