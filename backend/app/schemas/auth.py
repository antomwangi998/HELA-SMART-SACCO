"""Authentication and member self-registration API schemas."""
from pydantic import BaseModel, ConfigDict, Field, model_validator

class LoginRequest(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=80)
    phone: str | None = Field(default=None, min_length=9, max_length=16)
    password: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def require_identifier(self):
        if not self.username and not self.phone:
            raise ValueError("Provide a username or phone number")
        return self

class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    phone: str = Field(min_length=9, max_length=16)
    id_number: str = Field(min_length=4, max_length=40)
    email: str | None = Field(default=None, max_length=254)
    password: str = Field(min_length=12, max_length=128)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    username: str
    role: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    is_active: bool
    must_change_password: bool = False
    branch_id: str | None = None

class TokenResponse(BaseModel):
    access_token: str
    token: str
    token_type: str = "bearer"
    user: UserResponse

class RegisterResponse(BaseModel):
    access_token: str
    token: str
    token_type: str = "bearer"
    member_no: str
    message: str
    user: UserResponse


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
