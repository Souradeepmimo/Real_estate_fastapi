from passlib.context import CryptContext
pwd_cxt = CryptContext(schemes=["bcrypt"], deprecated="auto")

class Hash():
    def bcrypt(plainpassword):
        return pwd_cxt.hash(plainpassword)

    def verify(plainpassword,hashedpassword):
        return pwd_cxt.verify(plainpassword, hashedpassword)