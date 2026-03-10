from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.exceptions import AsyncHTTPClientException
from common.async_http_client.models import HttpRequestType, SessionObjectModel
from common.async_priority_client.const import (
    ASYNC_PRIORITY_HTTP_REQUEST_TIMEOUT,
    CUSTOMER_BY_GOOGLE_ID_ENDPOINT,
    CUSTOMER_SERIALS_ENDPOINT,
    ORDER_CREATION_ENDPOINT,
    PRIORITY_BASE_URL,
)
from common.async_priority_client.exceptions import PriorityOrderCreationException
from common.async_priority_client.models import (
    PriorityClientOrderResult,
    PriorityCustomerSerial,
    PriorityCustomerSerialsResponse,
    PriorityOrderBody,
    PriorityOrderResponse,
    PriorityRestCustomerDetails,
    PriorityRestCustomersResponse,
)
from common.async_priority_client.utils import concatenate_customer_ids, concatenate_customer_ids_fields


class PriorityRestClient(AsyncHTTPClient):
    def __init__(
        self,
        session_object: SessionObjectModel,
        basic_auth_key: str,
        timeout: float = ASYNC_PRIORITY_HTTP_REQUEST_TIMEOUT,
    ):
        super().__init__(base_url=PRIORITY_BASE_URL, session_object=session_object, timeout=timeout)
        self.headers = {"Authorization": f"Basic {basic_auth_key}"}

    async def get_customer_by_google_id(self, customer_id: str) -> PriorityRestCustomerDetails | None:
        """
        Get customer details from Priority REST API.
        :param customer_id: The ID of the customer to retrieve.
        :return: Customer details as a dictionary.
        """
        endpoint = CUSTOMER_BY_GOOGLE_ID_ENDPOINT.format(filter=concatenate_customer_ids([customer_id]))
        response = await self.request_to_model(
            method=HttpRequestType.GET, endpoint=endpoint, headers=self.headers, model=PriorityRestCustomersResponse
        )
        return response.customers[0] if response.customers else None

    async def get_customers_by_google_ids(
        self, google_customer_ids: list[str]
    ) -> list[PriorityRestCustomerDetails] | None:
        """
        Get customer details from Priority REST API.
        :param google_customer_ids: The IDs of the customers to retrieve.
        :return: Customer details as a dictionary.
        # should try fetching all customers with a google id, then filter them by the provided IDs.
        # use $filter=SPEC6 ne '' OR SPEC7 ne '' OR SPEC13 ne '' OR SPEC14 ne '' OR SPEC15 ne ''
        # Should extract all customers from SPECx fields and filter by the provided customer_ids.
        """
        endpoint = CUSTOMER_BY_GOOGLE_ID_ENDPOINT.format(filter=concatenate_customer_ids_fields())
        response = await self.request_to_model(
            method=HttpRequestType.GET, endpoint=endpoint, headers=self.headers, model=PriorityRestCustomersResponse
        )
        if not response.customers:
            return None
        google_ids_set = set(google_customer_ids)
        filtered_customers = [
            customer
            for customer in response.customers
            if any(google_id in google_ids_set for google_id in customer.google_customer_ids)
        ]

        return filtered_customers or None

    async def create_order(self, order: PriorityOrderBody) -> PriorityOrderResponse:
        """Create a new order in Priority system."""
        try:
            response = await self.request_to_model(
                method=HttpRequestType.POST,
                endpoint=ORDER_CREATION_ENDPOINT,
                headers=self.headers,
                json=order.model_dump(by_alias=True),
                model=PriorityOrderResponse,
            )
            return response
        except AsyncHTTPClientException as exc:
            status_code = exc.error_type.status
            message = f"Failed to create order in Priority system: {exc}"
            raise PriorityOrderCreationException(message=message, status_code=status_code, original_exception=exc)
        except Exception as exc:
            raise PriorityOrderCreationException(
                message=f"Unexpected error during Priority order creation: {exc}", original_exception=exc
            )

    async def create_orders(self, orders: list[PriorityOrderBody]) -> list[PriorityClientOrderResult]:
        """Create multiple orders from a list of order details."""
        results = []
        for order in orders:
            result = PriorityClientOrderResult()
            try:
                response = await self.create_order(order)
                result.data = response
            except Exception as exc:
                result.error = exc
            results.append(result)
        return results

    async def get_customer_serials(self, customer_id: str) -> list[PriorityCustomerSerial]:
        """
        Get all serials for a customer from shipping documents.
        :param customer_id: The Priority customer ID.
        :return: Flattened list of serials with product and shipping info.
        """
        endpoint = CUSTOMER_SERIALS_ENDPOINT.format(customer_id)
        response = await self.request_to_model(
            method=HttpRequestType.GET, endpoint=endpoint, headers=self.headers, model=PriorityCustomerSerialsResponse
        )

        serials = []
        for doc in response.documents:
            for trans_order in doc.trans_orders:
                for serial_item in trans_order.serials:
                    if serial_item.serial:
                        serials.append(
                            PriorityCustomerSerial(
                                customer_id=doc.customer_id,
                                customer_name=doc.customer_name,
                                source_id=str(doc.source_id),
                                shipping_order_id=doc.shipping_order_id,
                                shipping_date=doc.shipping_date,
                                shipping_status=doc.shipping_status,
                                order=trans_order.order,
                                invoice_num=trans_order.invoice_num,
                                eta=trans_order.eta,
                                sku=trans_order.sku,
                                name=trans_order.name,
                                serial=serial_item.serial,
                                sent_to_dep=bool(trans_order.pack_code and trans_order.pack_code.strip()),
                            )
                        )
        return serials
