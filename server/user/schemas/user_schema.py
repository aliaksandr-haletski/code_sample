import re
import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, StringConstraints, field_validator, model_validator, ConfigDict, Field

from server.user.enums.user_enums import UserTypeEnum


class BaseUserSchemaWithValidation(BaseModel):
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    password: str

    @field_validator("email")
    def validate_email(cls, value):
        if re.match(
            r"([A-Za-z0-9+]+[.\-_+])*[A-Za-z0-9+]+@[A-Za-z0-9-]+(\.[A-Z|a-z]{2,})+", value
        ):
            return value
        raise ValueError("Email does not satisfy requirements.")

    @field_validator("email")
    def validate_email_len(cls, value):
        len_ = len(value)
        if len_ < 2 or len_ > 256:
            raise ValueError("Min length of email is 2. Max length of email is 256")
        return value

    @field_validator("password")
    def validate_password(cls, value):
        """8-128 sym: one lowercase letter, one uppercase letter, one digit and one special character"""
        if re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]).{8,128}$", value):
            return value
        raise ValueError("Password must be 8-128 characters with at least one lowercase letter, one uppercase letter, one digit and one special character")

    @field_validator("phone")
    def validate_phone(cls, value):
        if value is None:
            return value
        if re.match(r"^(\+)[1-9][0-9\-\(\)\.]{8,15}$", value):
            return value
        raise ValueError("Phone doesn't match requirements")

    @field_validator("last_name")
    def validate_full_name(cls, value, info):
        first_name = info.data.get("first_name") if info.data.get("first_name") else ""
        if len(value) + len(first_name) > 40:
            raise ValueError("FullName more than 40 sym")
        return value

    @field_validator("first_name")
    def validate_first_name(cls, value):
        if len(value) < 2:
            raise ValueError("Name must be at least 2 characters")
        if len(value) > 50:
            raise ValueError("Name must not exceed 50 characters")
        if not re.match(r"^[^\d]", value, re.UNICODE):
            raise ValueError("Please enter a valid name")
        if re.search(r"\d", value):
            raise ValueError("Name cannot contain digits")
        if not re.match(r"^[\w\s\-']+$", value, re.UNICODE):
            raise ValueError("Name can only contain letters, spaces, hyphens, and apostrophes")
        return value

    @field_validator("last_name")
    def validate_last_name(cls, value):
        if len(value) < 2:
            raise ValueError("Name must be at least 2 characters")
        if len(value) > 50:
            raise ValueError("Name must not exceed 50 characters")
        if not re.match(r"^[^\d]", value, re.UNICODE):
            raise ValueError("Please enter a valid name")
        if re.search(r"\d", value):
            raise ValueError("Name cannot contain digits")
        if not re.match(r"^[\w\s\-']+$", value, re.UNICODE):
            raise ValueError("Name can only contain letters, spaces, hyphens, and apostrophes")
        return value

class GetUserSchema(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: Optional[str]
    type_: UserTypeEnum

    model_config = ConfigDict(from_attributes=True)


class UserProfileSchema(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: Optional[str]
    type_: UserTypeEnum
    is_email_verified: bool
    active: bool
    is_open_to_mentorship: bool
    is_open_to_be_mentor: bool
    show_mentor_request_message: bool
    is_student: bool = Field(..., description="Whether user is a student")

    model_config = ConfigDict(from_attributes=True)


class UserProfileWithRequestDateSchema(UserProfileSchema):
    """User profile schema with request date for potential students endpoint"""
    request_date: Optional[datetime.datetime] = Field(None, description="Date when the mentor request was created")

    model_config = ConfigDict(from_attributes=True)


class UserCreateSchema(BaseUserSchemaWithValidation):
    type_: Optional[UserTypeEnum] = UserTypeEnum.user
    is_open_to_mentorship: Optional[bool] = False
    is_open_to_be_mentor: Optional[bool] = False

    model_config = ConfigDict(from_attributes=True)


class UserRegistrationSchema(UserCreateSchema):
    confirm_password: str

    @field_validator("confirm_password")
    def passwords_match(cls, value, info):
        if value != info.data.get("password", ""):
            raise ValueError("Passwords doesn't match")
        return value


class UserPasswordScheme(BaseModel):
    password: str

    @field_validator("password")
    def validate_password(cls, value):
        """8-128 sym: one lowercase letter, one uppercase letter, one digit and one special character"""
        if re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]).{8,128}$", value):
            return value
        raise ValueError("Password must be 8-128 characters with at least one lowercase letter, one uppercase letter, one digit and one special character")


class UserUpdateScheme(BaseUserSchemaWithValidation):
    """Scheme for update"""

    email: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    phone: Optional[str]
    password: str
    new_password: Optional[str]
    retype_password: Optional[str]
    change_data_opt_code: Annotated[str, StringConstraints(max_length=4)]
    is_open_to_mentorship: Optional[bool]
    is_open_to_be_mentor: Optional[bool]

    @field_validator("retype_password")
    def passwords_match(cls, value, info):
        if value != info.data.get("new_password", ""):
            raise ValueError("Passwords doesn't match")
        return value


class UserProfileUpdateSchema(BaseModel):
    """Schema for updating user profile information (edit-account endpoint)"""
    
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if value is not None:
            # Remove all non-digit characters
            cleaned_phone = re.sub(r'\D', '', value)
            if len(cleaned_phone) < 10 or len(cleaned_phone) > 15:
                raise ValueError("Phone number must be between 10 and 15 digits")
            # Return in international format
            return f"+{cleaned_phone}"
        return value

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_names(cls, value):
        if value is not None:
            if len(value.strip()) < 2:
                raise ValueError("Name must be at least 2 characters long")
            if len(value.strip()) > 50:
                raise ValueError("Name must be no more than 50 characters long")
            if not re.match(r"^[^\d]", value.strip(), re.UNICODE):
                raise ValueError("Please enter a valid name")
            if re.search(r"\d", value.strip()):
                raise ValueError("Name cannot contain digits")
            if not re.match(r"^[\w\s\-']+$", value.strip(), re.UNICODE):
                raise ValueError("Name can only contain letters, spaces, hyphens, and apostrophes")
            return value.strip()
        return value


class LoginTokens(BaseModel):
    access_token: str
    refresh_token: str
    send_otp_code: bool = False


class UserLoginSchema(BaseModel):
    email: str
    password: str


class RefreshTokenScheme(BaseModel):
    token: str


class CreateUserAsMember(BaseModel):
    first_name: str
    last_name: str
    phone: Optional[str] = None
    type_: Optional[UserTypeEnum] = UserTypeEnum.user


class OPTCodeScheme(BaseModel):
    otp_code: Annotated[str, StringConstraints(max_length=4)]


class UserRecoveryPasswordSchema(BaseModel):
    email: str


class UserCheckRecoveryCodeSchema(BaseModel):
    email: str
    recovery_code: Annotated[str, StringConstraints(max_length=4, min_length=4)]


class UserResetPasswordSchema(BaseModel):
    email: str
    new_password: str
    new_confirm_password: str
    recovery_code: Annotated[str, StringConstraints(max_length=4, min_length=4)]

    @field_validator("new_password")
    def validate_password(cls, value):
        """8-128 sym: one lowercase letter, one uppercase letter, one digit and one special character"""
        if re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]).{8,128}$", value):
            return value
        raise ValueError("Password must be 8-128 characters with at least one lowercase letter, one uppercase letter, one digit and one special character")

    @field_validator("new_confirm_password")
    def passwords_match(cls, value, info):
        if value != info.data.get("new_password", ""):
            raise ValueError("Passwords doesn't match")
        return value


class ShortUserSchema(BaseModel):
    id: int
    full_name: str

    model_config = ConfigDict(from_attributes=True)


class NotificationToken(BaseModel):
    token: str


class MentorParticipationSchema(BaseModel):
    """Schema for managing mentor program participation"""
    is_open_to_be_mentor: bool


class MentoringParticipationSchema(BaseModel):
    """Schema for managing mentoring participation (wanting to be a student)"""
    is_open_to_mentorship: bool


class ChangePasswordSchema(BaseModel):
    """Schema for changing user password"""
    current_password: str
    new_password: str
    confirm_new_password: str

    @field_validator("new_password")
    def validate_password(cls, value):
        """8-128 sym: one lowercase letter, one uppercase letter, one digit and one special character"""
        if re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]).{8,128}$", value):
            return value
        raise ValueError("Password must be 8-128 characters with at least one lowercase letter, one uppercase letter, one digit and one special character")

    @field_validator("confirm_new_password")
    def passwords_match(cls, value, info):
        if value != info.data.get("new_password", ""):
            raise ValueError("Passwords doesn't match")
        return value

    @model_validator(mode='after')
    def validate_passwords_different(self):
        """Validate that new password is different from current password"""
        if self.current_password == self.new_password:
            raise ValueError("New password must be different from current password")
        return self


# Reader Settings Schemas
class ReaderSettingsBase(BaseModel):
    font_size: int = 16
    font_weight: str = "normal"
    
    @field_validator("font_size")
    @classmethod
    def validate_font_size(cls, v):
        if v < 8 or v > 72:
            raise ValueError("Font size must be between 8 and 72 pixels")
        return v
    
    @field_validator("font_weight")
    @classmethod
    def validate_font_weight(cls, v):
        valid_weights = ["normal", "bold", "100", "200", "300", "400", "500", "600", "700", "800", "900"]
        if v not in valid_weights:
            raise ValueError(f"Font weight must be one of: {', '.join(valid_weights)}")
        return v


class ReaderSettingsCreate(ReaderSettingsBase):
    pass


class ReaderSettingsUpdate(BaseModel):
    font_size: Optional[int] = None
    font_weight: Optional[str] = None
    
    @field_validator("font_size")
    @classmethod
    def validate_font_size(cls, v):
        if v is not None and (v < 8 or v > 72):
            raise ValueError("Font size must be between 8 and 72 pixels")
        return v
    
    @field_validator("font_weight")
    @classmethod
    def validate_font_weight(cls, v):
        if v is not None:
            valid_weights = ["normal", "bold", "100", "200", "300", "400", "500", "600", "700", "800", "900"]
            if v not in valid_weights:
                raise ValueError(f"Font weight must be one of: {', '.join(valid_weights)}")
        return v


class ReaderSettingsRead(ReaderSettingsBase):
    id: int
    user_id: int
    created_at: datetime.datetime
    updated_on: datetime.datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmailChangeRequest(BaseModel):
    new_email: str
    password: str

    @field_validator("new_email")
    def validate_email(cls, value):
        if re.match(
            r"([A-Za-z0-9+]+[.\-_+])*[A-Za-z0-9+]+@[A-Za-z0-9-]+(\.[A-Z|a-z]{2,})+", value
        ):
            return value
        raise ValueError("Email does not satisfy requirements.")

    @field_validator("new_email")
    def validate_email_len(cls, value):
        len_ = len(value)
        if len_ < 2 or len_ > 256:
            raise ValueError("Min length of email is 2. Max length of email is 256")
        return value


class EmailChangeConfirm(BaseModel):
    otp_code: str

    @field_validator("otp_code")
    def validate_otp_code(cls, value):
        if not value or len(value) < 4:
            raise ValueError("OTP code must be at least 4 characters long")
        return value


class EmailChangeResponse(BaseModel):
    message: str
    new_email: str

    model_config = ConfigDict(from_attributes=True)

class EmailChangeConfirmResponse(BaseModel):
    message: str
    old_email: str
    new_email: str

    model_config = ConfigDict(from_attributes=True)
