from fastapi import APIRouter
from .models import MessageRequest,Response,ClearRequest


def create_assistant_router(service):
    router=APIRouter(prefix='/api/assistant',tags=['offline-first campus assistant'])
    @router.get('/status')
    async def status():return service.status()
    @router.post('/message',response_model=Response)
    async def message(request:MessageRequest):return await service.message(request)
    @router.post('/clear')
    async def clear(request:ClearRequest):return service.clear(request.session_id)
    return router
