from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.order import Order
from app.models.return_request import ReturnRequest
from app.schemas.orders import ReturnRequestResponse, CreateReturnRequest
from app.services.auth_service import get_current_user
from app.ai.tools import check_return_eligibility, create_return_request

router = APIRouter(prefix="/api/returns", tags=["returns"])


@router.get("", response_model=list[ReturnRequestResponse])
async def list_my_returns(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ReturnRequest)
        .where(ReturnRequest.user_id == current_user.id)
        .order_by(ReturnRequest.created_at.desc())
    )
    returns = result.scalars().all()
    return [
        ReturnRequestResponse(
            id=r.id,
            order_id=r.order_id,
            reason=r.reason,
            status=r.status.value,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in returns
    ]


@router.post("", response_model=ReturnRequestResponse, status_code=201)
async def submit_return(
    request: CreateReturnRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await create_return_request(
        order_number=request.order_number,
        reason=request.reason,
        user=current_user,
        db=db,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Return request failed"))

    # Fetch the created return
    return_result = await db.execute(
        select(ReturnRequest).where(ReturnRequest.id == result["return_id"])
    )
    ret = return_result.scalar_one()
    return ReturnRequestResponse(
        id=ret.id,
        order_id=ret.order_id,
        reason=ret.reason,
        status=ret.status.value,
        created_at=ret.created_at,
        updated_at=ret.updated_at,
    )
