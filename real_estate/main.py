from fastapi import FastAPI,Depends,status,Response,HTTPException
from pydantic import BaseModel
from real_estate import schemas,models,hashing

from real_estate.database import engine, Sessionlocal,get_db
from sqlalchemy.orm import Session
from typing import List

from real_estate.router import admin
from real_estate.router import user
from real_estate.router import authentication
from real_estate.router import booking
from real_estate.router import favourite
from real_estate.router import image_upload
from real_estate.router import messages
from real_estate.router import admin
from real_estate.router import properties
from real_estate.router import chat_bot
from real_estate.router import requestpassword
from slowapi import  _rate_limit_exceeded_handler

from slowapi.errors import RateLimitExceeded
from real_estate.utils.limiter_utils import limiter

app = FastAPI()

models.Base.metadata.create_all(engine)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


app.include_router(user.router)
app.include_router(authentication.router)
app.include_router(booking.router)
app.include_router(favourite.router)
app.include_router(image_upload.router)
app.include_router(messages.router)
app.include_router(admin.router)
app.include_router(properties.router)
app.include_router(chat_bot.router)
app.include_router(requestpassword.router)