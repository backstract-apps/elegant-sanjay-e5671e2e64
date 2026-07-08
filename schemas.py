from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class CheckIns(BaseModel):
    habit_id: Optional[Union[int, float]]=None
    checked_in_date_dt: Any
    created_at_dt: Optional[Any]=None


class ReadCheckIns(BaseModel):
    habit_id: Optional[Union[int, float]]=None
    checked_in_date_dt: Any
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class HabitStreaks(BaseModel):
    habit_id: Optional[Union[int, float]]=None
    current_streak: Optional[Union[int, float]]=None
    best_streak: Optional[Union[int, float]]=None
    total_completions: Optional[Union[int, float]]=None
    last_updated_dt: Optional[Any]=None


class ReadHabitStreaks(BaseModel):
    habit_id: Optional[Union[int, float]]=None
    current_streak: Optional[Union[int, float]]=None
    best_streak: Optional[Union[int, float]]=None
    total_completions: Optional[Union[int, float]]=None
    last_updated_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Habits(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    gradient_theme: str
    schedule_type: str
    custom_days: Optional[str]=None
    is_archived: Optional[Union[int, float]]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadHabits(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    gradient_theme: str
    schedule_type: str
    custom_days: Optional[str]=None
    is_archived: Optional[Union[int, float]]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostHabits(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    gradient_theme: str = Field(..., max_length=100)
    schedule_type: str = Field(..., max_length=100)
    custom_days: Optional[str]=None
    is_archived: Optional[Union[int, float]]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostHabitStreaks(BaseModel):
    habit_id: Optional[int]=None
    current_streak: Optional[int]=None
    best_streak: Optional[int]=None
    total_completions: Optional[int]=None
    last_updated_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutHabitStreaksId(BaseModel):
    id: str = Field(..., max_length=100)
    habit_id: Optional[int]=None
    current_streak: Optional[int]=None
    best_streak: Optional[int]=None
    total_completions: Optional[int]=None
    last_updated_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCheckIns(BaseModel):
    habit_id: Optional[int]=None
    checked_in_date_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCheckInsId(BaseModel):
    id: str = Field(..., max_length=100)
    habit_id: Optional[int]=None
    checked_in_date_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutHabitsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    name: str = Field(..., max_length=100)
    gradient_theme: str = Field(..., max_length=100)
    schedule_type: str = Field(..., max_length=100)
    custom_days: Optional[str]=None
    is_archived: Optional[int]=None
    sort_order: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetHabitsIdQueryParams(BaseModel):
    """Query parameter validation for get_habits_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCheckInsIdQueryParams(BaseModel):
    """Query parameter validation for get_check_ins_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetHabitStreaksIdQueryParams(BaseModel):
    """Query parameter validation for get_habit_streaks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteHabitStreaksIdQueryParams(BaseModel):
    """Query parameter validation for delete_habit_streaks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCheckInsIdQueryParams(BaseModel):
    """Query parameter validation for delete_check_ins_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteHabitsIdQueryParams(BaseModel):
    """Query parameter validation for delete_habits_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
