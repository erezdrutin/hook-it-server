from fastapi import APIRouter, Request

from common.jira_client.consts import JIRA_DEFAULT_MAX_RESULTS
from common.jira_client.models import JiraComment, JiraIssue
from services.hook_core.integrations.jira.models import AddCommentRequest, CreateIssueRequest, UpdateIssueRequest
from services.hook_core.integrations.jira.provider import JiraProvider

router = APIRouter()


def _provider(subdomain: str, email: str, api_token: str) -> JiraProvider:
    return JiraProvider(subdomain=subdomain, email=email, api_token=api_token)


@router.get("/issues")
def list_issues(
    request: Request,
    subdomain: str,
    email: str,
    api_token: str,
    jql: str | None = None,
    max_results: int = JIRA_DEFAULT_MAX_RESULTS,
) -> list[JiraIssue]:
    return _provider(subdomain, email, api_token).list_issues(jql=jql, max_results=max_results)


@router.get("/issues/{issue_key}")
def get_issue(request: Request, issue_key: str, subdomain: str, email: str, api_token: str) -> JiraIssue:
    return _provider(subdomain, email, api_token).get_issue(issue_key)


@router.post("/issues")
def create_issue(request: Request, subdomain: str, email: str, api_token: str, body: CreateIssueRequest) -> JiraIssue:
    return _provider(subdomain, email, api_token).create_issue(
        project_key=body.project_key,
        summary=body.summary,
        description=body.description,
        issue_type=body.issue_type,
        labels=body.labels,
        assignee=body.assignee,
        extra_fields=body.extra_fields,
    )


@router.post("/issues/{issue_key}/comments")
def add_comment(
    request: Request, issue_key: str, subdomain: str, email: str, api_token: str, body: AddCommentRequest
) -> JiraComment:
    return _provider(subdomain, email, api_token).add_comment(issue_key, body.body)


@router.patch("/issues/{issue_key}")
def update_issue(
    request: Request, issue_key: str, subdomain: str, email: str, api_token: str, body: UpdateIssueRequest
) -> JiraIssue:
    return _provider(subdomain, email, api_token).update_issue(issue_key, body.fields)
