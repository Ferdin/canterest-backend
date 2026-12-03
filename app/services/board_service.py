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

def get_board_covers(db: Session, board_ids: list[int], limit: int = 3) -> dict[int, list[str]]:
    """Maps each board id to the images of its most recently added published pins, newest first."""
    if not board_ids:
        return {}

    entries: dict[int, list[tuple[datetime, str]]] = {}

    own_pins = (
        db.query(Pin.board_id, Pin.created_at, Pin.media_url)
        .filter(Pin.board_id.in_(board_ids), Pin.status == "published")
        .all()
    )
    saved_pins = (
        db.query(PinSave.board_id, PinSave.created_at, Pin.media_url)
        .join(Pin, Pin.id == PinSave.pin_id)
        .filter(PinSave.board_id.in_(board_ids), Pin.status == "published")
        .all()
    )

    for board_id, added_at, url in [*own_pins, *saved_pins]:
        if added_at is not None:
            entries.setdefault(board_id, []).append((added_at, url))

    covers: dict[int, list[str]] = {}
    for board_id, items in entries.items():
        urls: list[str] = []
        for _, url in sorted(items, key=lambda item: item[0], reverse=True):
            if url not in urls:  # a pin both created on and saved to a board counts once
                urls.append(url)
            if len(urls) == limit:
                break
        covers[board_id] = urls
    return covers    