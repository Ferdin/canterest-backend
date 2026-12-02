from sqlalchemy.orm import Session
from app.models.board import Board
from app.schemas.board import BoardCreate, BoardUpdate
from app.models.pin import Pin
from app.models.pin_save import PinSave

def create_board(db: Session, owner_id: int, payload: BoardCreate) -> Board:
    board = Board(owner_id=owner_id, **payload.model_dump())
    db.add(board)
    db.commit()
    db.refresh(board)
    return board


def update_board(db: Session, board_id: int, owner_id: int, payload: BoardUpdate) -> Board | None:
    board = db.query(Board).filter(Board.id == board_id, Board.owner_id == owner_id).first()
    if not board:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(board, field, value)
    db.commit()
    db.refresh(board)
    return board


def get_boards(db: Session, owner_id: int | None = None) -> list[Board]:
    query = db.query(Board)
    if owner_id is not None:
        query = query.filter(Board.owner_id == owner_id)
    return query.order_by(Board.created_at.desc()).all()


def get_board(db: Session, board_id: int) -> Board | None:
    return db.query(Board).filter(Board.id == board_id).first()


def delete_board(db: Session, board_id: int, owner_id: int) -> bool:
    board = db.query(Board).filter(Board.id == board_id, Board.owner_id == owner_id).first()
    if not board:
        return False
    db.delete(board)
    db.commit()
    return True

def get_board_covers(db: Session, board_ids: list[int]) -> dict[int, str]:
    """Maps each board id to the image of its most recently added published pin."""
    if not board_ids:
        return {}

    latest: dict[int, tuple[datetime, str]] = {}

    def consider(board_id: int, added_at: datetime | None, url: str) -> None:
        if added_at is None:
            return
        current = latest.get(board_id)
        if current is None or added_at > current[0]:
            latest[board_id] = (added_at, url)

    # The user's own pins created on these boards.
    own_pins = (
        db.query(Pin.board_id, Pin.created_at, Pin.media_url)
        .filter(Pin.board_id.in_(board_ids), Pin.status == "published")
        .all()
    )
    for board_id, added_at, url in own_pins:
        consider(board_id, added_at, url)

    # Pins saved to these boards, dated by when they were saved.
    saved_pins = (
        db.query(PinSave.board_id, PinSave.created_at, Pin.media_url)
        .join(Pin, Pin.id == PinSave.pin_id)
        .filter(PinSave.board_id.in_(board_ids), Pin.status == "published")
        .all()
    )
    for board_id, added_at, url in saved_pins:
        consider(board_id, added_at, url)

    return {board_id: url for board_id, (_, url) in latest.items()}    