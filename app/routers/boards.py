from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db 
from app.core.dependencies import get_current_user, get_current_user_optional
from app.models.user import User
from app.schemas.board import BoardCreate, BoardUpdate, BoardOut
from app.services import board_service

router = APIRouter(prefix="/boards", tags=["boards"])

def with_covers(db: Session, boards: list) -> list[BoardOut]:
    covers = board_service.get_board_covers(db, [board.id for board in boards])
    return [
        BoardOut.model_validate(board).model_copy(
            update={
                "cover_images": covers.get(board.id, []),
                "cover_image_url": (covers.get(board.id) or [None])[0],
            }
        )
        for board in boards
    ]

@router.post("", response_model=BoardOut)
def create_board(
    payload: BoardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return board_service.create_board(db, owner_id=current_user.id, payload=payload)

@router.get("", response_model=list[BoardOut])
def list_boards(
    mine: bool = False,
    username: str | None = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional)
):
    owner_id = None

    if mine:
        if not current_user:
            raise HTTPException(401, "Not authenticated")
        owner_id = current_user.id
    elif username:
        target_user = db.query(User).filter(User.username == username).first()
        if not target_user:
            raise HTTPException(404, "User not found")
        owner_id = target_user.id
    else:
        raise HTTPException(400, "Pass mine=true or a username")
    boards = board_service.get_boards(db, owner_id=owner_id)

    # public viewers never see someone else's secret boards
    if username and (not current_user or current_user.id != owner_id):
        boards = [b for b in boards if not b.is_secret]

    return with_covers(db, boards)

@router.get("/{board_id}", response_model=BoardOut)
def get_board(board_id: int, db: Session = Depends(get_db)):
    board = board_service.get_board(db, board_id)
    if not board:
        raise HTTPException(404, "Board not found")
    return with_covers(db, [board])[0]

@router.patch("/{board_id}", response_model=BoardOut)
def update_board(
    board_id: int,
    payload: BoardUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    board = board_service.update_board(db, board_id, owner_id=current_user.id, payload=payload)
    if not board:
        raise HTTPException(404, "Board not found")
    return board

@router.delete("/{board_id}", status_code=204)
def delete_board(
    board_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted = board_service.delete_board(db, board_id, owner_id=current_user.id)
    if not deleted:
        raise HTTPException(404, "Board not found")