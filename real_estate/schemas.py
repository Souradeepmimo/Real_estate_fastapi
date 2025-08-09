from pydantic import BaseModel
from typing import List,Optional
from datetime import datetime,date,time
from pydantic import BaseModel, EmailStr
from pydantic import ConfigDict

class User(BaseModel):
    username:str 
    email:str
    password :str
    phoneNumber:str
    role :str
    
class ResUser(BaseModel):
    username:str 
    email:str
    phoneNumber:str
    role :str
    created_at:datetime
    
    class Config():
        from_attributes=True

class UpdateUser(BaseModel):
    username:str 
    email:str
    phoneNumber:str

    class Config():
        from_attributes=True

class Role(BaseModel):
    role:str 

    class Config():
        from_attributes = True

class Property(BaseModel):
    title :str
    description :str
    price :int
    location : str
    property_type :str    

    is_available :bool
   

class ShowProperty(Property):
    listed_by_user : ResUser
    created_at : datetime
    class Config():
        from_attributes=True

class Booking(BaseModel):
    user_id :int
    property_id :int
    status:str  
    created_at:datetime

class ReqBooking(BaseModel):
    property_id:int

class Favourites(BaseModel):
    user_id:int
    property_id:int
    created_at :datetime

class ShowFavourites(Favourites):
    property : ShowProperty
   # user : ResUser

    class Config():
        from_attributes = True

class Contact_Message(BaseModel):
    #user_id :int
    property_id :int
    message :str
   # sent_at :datetime
    

class Propertymessage(BaseModel):
    message:str
    user:ResUser
    property:ShowProperty

    class Config():
        from_attributes = True

class ShowMessagesForUser(Contact_Message):
    property:ShowProperty

    class Config():
        from_attributes = True


class ShowMessages(Contact_Message):
    user:ResUser
    property:ShowProperty

    class Config():
        from_attributes = True

class ShowBooking(Booking):
    user : ResUser
    property:ShowProperty
    

    class Config():
        from_attributes = True

class PropertyImage(BaseModel):
   # user_id:int
  #  property_id:int
    url:str 
    uploader:ResUser
    property:ShowProperty

    class Config():
        from_attributes = True


class Token(BaseModel):
    access_token:str 
    token_type:str 

class TokenData(BaseModel):
    email:Optional[str]

class ChatRequest(BaseModel):
    message:str 

class DisplayUser(ResUser):
    booking:List[ShowBooking]
    favourites:List[ShowFavourites]
    messages:List[ShowMessages]

    class Config():
        from_attributes = True


class PropertyOut(BaseModel):
    id: int
    title: str
    description: str
    price: float
    location: str
    property_type: str
    is_available: bool
    listed_by: int
    created_at: datetime  

    class Config:
        from_attributes = True

class PasswordResetRequest(BaseModel):
    email:str


class RequestPassword(BaseModel):
    new_password:str

