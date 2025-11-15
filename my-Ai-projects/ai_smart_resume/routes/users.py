# routes/users.py
from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["Users"])

# Since AiSmartResume does not require login/signup,
# this router is mostly optional.

@router.get("/")
def read_users():
    """
    Optional: This could be used to list all customers
    who submitted resumes (if you want to track them separately).
    """
    return {"message": "No user accounts required in AiSmartResume."}
