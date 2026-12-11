from pydantic import BaseModel


class DecodedCoreSetting(BaseModel):
    name: str
    nickname: str
    ownerName: str
    isMultiBranch: bool
    isActive: bool
    isUsingExpirationDate: bool = True
    price: int


class ServinStatusResponse(BaseModel):
    nickname: str
    isActive: bool
    isMultiBranch: bool
    isUsingExpirationDate: bool
