from fastapi import APIRouter, Depends, status, HTTPException, BackgroundTasks,Request
from sqlalchemy.orm import Session
from real_estate import database, schemas, models,hashing
from real_estate.task.email_utils import send_email
from datetime import timedelta
from real_estate.router import oauth2,token
from real_estate.router.token import verifyToken
from slowapi.util import get_remote_address
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.extension import Limiter as LimiterExtension
from fastapi import Request

from real_estate.utils.limiter_utils import limiter

router  = APIRouter(tags=['PasswordReset'])

get_db = database.get_db

@router.post("/passwordresetrequest")
@limiter.limit("2/minute")
def request_reset_password(request: Request,
    body: schemas.PasswordResetRequest,
    background_tasks: BackgroundTasks,db: Session = Depends(get_db)):


    user = db.query(models.User).filter(models.User.email==body.email).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"user not found")

    reset_token = token.create_access_token(data={'sub':user.email})

    reset_link = f"http://localhost:8000/reset-password?token={reset_token}"
    subject = "🔑 Password Reset Request"
    content = f"""
        Hi {user.username},

        You requested a password reset. Click the link below to reset your password:

        {reset_link}

        This link is valid for 15 minutes. If you did not request this, please ignore this email.

        - Team Bradley Real Estate
        """

    send_email.delay(user.email,subject,content)
    return {"Message":"Password reset link sent to your email"}

@router.post("/reset-password")
def passwordreset(token:str,request:schemas.RequestPassword,db:Session=Depends(get_db)):
   
    credentials_exception =  HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials")

    try:
        token_data = verifyToken(token,credentials_exception)

        user_email = token_data.email
    except :
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

    user = db.query(models.User).filter(models.User.email==user_email).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

    hashed_password = hashing.Hash.bcrypt(request.new_password)

    user.password = hashed_password

    db.commit()

    return {"Message":"Password Reset Sucessfull"}