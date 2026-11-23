from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db


# Placeholder dependency for getting the current user
def get_current_user(db: Session = Depends(get_db)):
    # To be implemented
    pass
