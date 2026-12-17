from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.permissions import current_identity, require_staff_role
from app.db.session import get_db
from app.models import Organisation, OrganisationTransaction, PlayerDeal
from app.schemas.organisation import (
    OrganisationResponse,
    PlayerDealCreate,
    PlayerDealDecision,
)
from app.services.organisation_service import OrganisationService

router = APIRouter(prefix="/organisations", tags=["organisations"])


@router.get('', response_model=list[OrganisationResponse])
async def list_organisations(db: AsyncSession = Depends(get_db), identity: dict = Depends(current_identity)):
    organisation_id = identity.get("organisation_id")
    if organisation_id is None:
        result = await db.execute(select(Organisation).order_by(Organisation.id))
    else:
        result = await db.execute(select(Organisation).where(Organisation.id == organisation_id))
    return result.scalars().all()


@router.get("/mine")
async def my_organisation(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    try:
        return await OrganisationService(db).overview(identity.get("organisation_id"))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/mine/transactions")
async def my_transactions(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = identity.get("organisation_id")
    if organisation_id is None:
        raise HTTPException(status_code=403, detail="A club is required to view transactions")
    result = await db.execute(
        select(OrganisationTransaction)
        .where(OrganisationTransaction.organisation_id == organisation_id)
        .order_by(OrganisationTransaction.created_at.desc(), OrganisationTransaction.id.desc())
        .limit(100)
    )
    return list(result.scalars().all())


@router.get("/mine/deals")
async def my_deals(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = identity.get("organisation_id")
    if organisation_id is None:
        raise HTTPException(status_code=403, detail="A club is required to manage player deals")
    result = await db.execute(
        select(PlayerDeal)
        .options(selectinload(PlayerDeal.player))
        .where(
            (PlayerDeal.buyer_organisation_id == organisation_id)
            | (PlayerDeal.seller_organisation_id == organisation_id)
        )
        .order_by(PlayerDeal.created_at.desc(), PlayerDeal.id.desc())
    )
    return [
        {
            "id": deal.id,
            "player_id": deal.player_id,
            "player_name": f"{deal.player.first_name} {deal.player.last_name}",
            "deal_type": deal.deal_type,
            "amount_usd": deal.amount_usd,
            "currency_used": deal.currency_used,
            "exchange_rate": deal.exchange_rate,
            "converted_amount": deal.converted_amount,
            "loan_months": deal.loan_months,
            "buyer_organisation_id": deal.buyer_organisation_id,
            "seller_organisation_id": deal.seller_organisation_id,
            "status": deal.status,
            "created_at": deal.created_at,
            "responded_at": deal.responded_at,
            "loan_ends_at": deal.loan_ends_at,
            "is_incoming": deal.seller_organisation_id == organisation_id,
        }
        for deal in result.scalars().all()
    ]


@router.post("/mine/deals", status_code=status.HTTP_201_CREATED)
async def create_player_deal(
    request: PlayerDealCreate,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_staff_role),
):
    try:
        return await OrganisationService(db).create_deal(
            identity.get("organisation_id"),
            request,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/mine/deals/{deal_id}/decision")
async def decide_player_deal(
    deal_id: int,
    request: PlayerDealDecision,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_staff_role),
):
    try:
        return await OrganisationService(db).decide_deal(
            identity.get("organisation_id"),
            deal_id,
            request.accepted,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
