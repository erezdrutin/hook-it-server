from asyncio import Semaphore

from aiohttp import ClientSession, ClientTimeout, TCPConnector

from common.async_http_client.exceptions import SessionManagerException
from common.async_http_client.models import SessionObjectModel


class SessionManager:
    _client_sessions: dict[str, ClientSession] = {}
    _semaphores: dict[str, Semaphore] = {}

    @classmethod
    def create_client_session(cls, session_object: SessionObjectModel) -> ClientSession:
        try:
            timeout = ClientTimeout(total=session_object.timeout)
            connector = TCPConnector(limit_per_host=session_object.pool_size)
            client_session = ClientSession(timeout=timeout, connector=connector)
            cls._client_sessions[str(session_object)] = client_session
            return client_session
        except Exception as err:
            raise SessionManagerException(session_object=session_object, exception=err)

    @classmethod
    def get_client_session(cls, session_object: SessionObjectModel) -> ClientSession:
        client_session = cls._client_sessions.get(str(session_object))
        return client_session

    @classmethod
    def get_or_create_client_session(cls, session_object: SessionObjectModel) -> ClientSession:
        client_session = cls.get_client_session(session_object)
        if client_session and not client_session.closed:
            return client_session
        return cls.create_client_session(session_object=session_object)

    @classmethod
    def get_or_create_client_semaphore(cls, session_object: SessionObjectModel) -> Semaphore:
        session_object_str = str(session_object)
        cls._semaphores[str(session_object)] = cls._semaphores.get(session_object_str) or Semaphore(
            session_object.pool_size
        )
        return cls._semaphores[session_object_str]

    @classmethod
    async def close_session(cls, session_object: SessionObjectModel) -> None:
        client_session = cls.get_client_session(session_object)
        if not client_session:
            return
        if not client_session.closed:
            await client_session.close()
        cls._client_sessions.pop(str(session_object), None)

    @classmethod
    async def close_all_sessions(cls) -> None:
        for session_name, session in cls._client_sessions.items():
            await session.close()
