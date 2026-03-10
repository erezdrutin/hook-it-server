"""Sanity tests for Microsoft Entra ID integration."""

from services.hook_core.integrations.microsoft_entra_id.models import (
    MicrosoftEntraIdUser,
    MicrosoftEntraResponse,
    MicrosoftEntraUserParams,
)


class TestMicrosoftEntraIdUserModel:
    def test_transform_basic_user(self):
        raw = {"id": "entra-1", "displayName": "John Entra", "mail": "john@entra.com", "accountEnabled": False}
        user = MicrosoftEntraIdUser.model_validate(raw)
        assert user.id == "entra-1"
        assert user.full_name == "John Entra"
        assert user.email == "john@entra.com"

    def test_transform_with_phones(self):
        raw = {
            "id": "entra-2",
            "displayName": "Phone User",
            "mail": "phone@entra.com",
            "mobilePhone": "+111",
            "businessPhones": ["+222", "+333"],
        }
        user = MicrosoftEntraIdUser.model_validate(raw)
        assert user.phone == "+111"

    def test_fallback_to_upn_when_no_mail(self):
        raw = {"id": "entra-3", "displayName": "UPN User", "userPrincipalName": "upn@entra.com"}
        user = MicrosoftEntraIdUser.model_validate(raw)
        assert user.email == "upn@entra.com"

    def test_transform_with_job_title(self):
        raw = {"id": "entra-4", "displayName": "Titled User", "mail": "titled@entra.com", "jobTitle": "Senior Engineer"}
        user = MicrosoftEntraIdUser.model_validate(raw)
        assert "Senior Engineer" in user.tags


class TestMicrosoftEntraResponse:
    def test_transform_graph_response(self):
        raw = {
            "value": [
                {"id": "1", "displayName": "User One", "mail": "one@entra.com"},
                {"id": "2", "displayName": "User Two", "mail": "two@entra.com"},
            ],
            "@odata.nextLink": "https://graph.microsoft.com/v1.0/users?$skip=2",
        }
        response = MicrosoftEntraResponse.model_validate(raw)
        assert len(response.users) == 2
        assert response.next_link is not None


class TestMicrosoftEntraUserParams:
    def test_default_params(self):
        params = MicrosoftEntraUserParams()
        query = params.to_query_params()
        assert "$top" in query
        assert query["$top"] == 999
        assert "$select" in query
        assert "id" in query["$select"]

    def test_custom_params(self):
        params = MicrosoftEntraUserParams(top=10, select=["id", "displayName"])
        query = params.to_query_params()
        assert query["$top"] == 10
        assert query["$select"] == "id,displayName"
