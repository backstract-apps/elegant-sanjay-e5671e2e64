from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_habits_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Habits)
    query = query.filter(and_(models.Habits.id == id))

    habits_one = query.first()

    habits_one = (
        (habits_one.to_dict() if hasattr(habits_one, "to_dict") else vars(habits_one))
        if habits_one
        else habits_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habits_one": habits_one},
    }
    return res


async def post_habits(
    request: Request,
    db: Session,
    raw_data: schemas.PostHabits,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    gradient_theme: str = raw_data.gradient_theme
    schedule_type: str = raw_data.schedule_type
    custom_days: str = raw_data.custom_days
    is_archived: Union[int, float] = raw_data.is_archived
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "user_id": user_id,
        "sort_order": sort_order,
        "custom_days": custom_days,
        "is_archived": is_archived,
        "created_at_dt": created_at_dt,
        "schedule_type": schedule_type,
        "gradient_theme": gradient_theme,
    }
    new_habits = models.Habits(**record_to_be_added)
    db.add(new_habits)
    db.commit()
    db.refresh(new_habits)
    habits_inserted_record = new_habits.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habits_inserted_record": habits_inserted_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """K85P6BYwl4m7HEtZf6xZHXxbSwt3s2hIo_jTtiGcJNg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """K85P6BYwl4m7HEtZf6xZHXxbSwt3s2hIo_jTtiGcJNg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """K85P6BYwl4m7HEtZf6xZHXxbSwt3s2hIo_jTtiGcJNg=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_check_ins(
    request: Request,
    db: Session,
):

    query = db.query(models.CheckIns)

    check_ins_all = query.all()
    check_ins_all = (
        [new_data.to_dict() for new_data in check_ins_all]
        if check_ins_all
        else check_ins_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"check_ins_all": check_ins_all},
    }
    return res


async def get_check_ins_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CheckIns)
    query = query.filter(and_(models.CheckIns.id == id))

    check_ins_one = query.first()

    check_ins_one = (
        (
            check_ins_one.to_dict()
            if hasattr(check_ins_one, "to_dict")
            else vars(check_ins_one)
        )
        if check_ins_one
        else check_ins_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"check_ins_one": check_ins_one},
    }
    return res


async def get_habits(
    request: Request,
    db: Session,
):

    query = db.query(models.Habits)

    habits_all = query.all()
    habits_all = (
        [new_data.to_dict() for new_data in habits_all] if habits_all else habits_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habits_all": habits_all},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_habit_streaks(
    request: Request,
    db: Session,
):

    query = db.query(models.HabitStreaks)

    habit_streaks_all = query.all()
    habit_streaks_all = (
        [new_data.to_dict() for new_data in habit_streaks_all]
        if habit_streaks_all
        else habit_streaks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habit_streaks_all": habit_streaks_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_habit_streaks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HabitStreaks)
    query = query.filter(and_(models.HabitStreaks.id == id))

    habit_streaks_one = query.first()

    habit_streaks_one = (
        (
            habit_streaks_one.to_dict()
            if hasattr(habit_streaks_one, "to_dict")
            else vars(habit_streaks_one)
        )
        if habit_streaks_one
        else habit_streaks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habit_streaks_one": habit_streaks_one},
    }
    return res


async def post_habit_streaks(
    request: Request,
    db: Session,
    raw_data: schemas.PostHabitStreaks,
):
    habit_id: Union[int, float] = raw_data.habit_id
    current_streak: Union[int, float] = raw_data.current_streak
    best_streak: Union[int, float] = raw_data.best_streak
    total_completions: Union[int, float] = raw_data.total_completions
    last_updated_dt: str = convert_to_datetime(raw_data.last_updated_dt)

    record_to_be_added = {
        "habit_id": habit_id,
        "best_streak": best_streak,
        "current_streak": current_streak,
        "last_updated_dt": last_updated_dt,
        "total_completions": total_completions,
    }
    new_habit_streaks = models.HabitStreaks(**record_to_be_added)
    db.add(new_habit_streaks)
    db.commit()
    db.refresh(new_habit_streaks)
    habit_streaks_inserted_record = new_habit_streaks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habit_streaks_inserted_record": habit_streaks_inserted_record},
    }
    return res


async def put_habit_streaks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutHabitStreaksId,
):
    id: str = raw_data.id
    habit_id: Union[int, float] = raw_data.habit_id
    current_streak: Union[int, float] = raw_data.current_streak
    best_streak: Union[int, float] = raw_data.best_streak
    total_completions: Union[int, float] = raw_data.total_completions
    last_updated_dt: str = convert_to_datetime(raw_data.last_updated_dt)

    query = db.query(models.HabitStreaks)
    query = query.filter(and_(models.HabitStreaks.id == id))
    habit_streaks_edited_record = query.first()

    if habit_streaks_edited_record:
        for key, value in {
            "id": id,
            "habit_id": habit_id,
            "best_streak": best_streak,
            "current_streak": current_streak,
            "last_updated_dt": last_updated_dt,
            "total_completions": total_completions,
        }.items():
            setattr(habit_streaks_edited_record, key, value)

        db.commit()

        db.refresh(habit_streaks_edited_record)

        habit_streaks_edited_record = (
            habit_streaks_edited_record.to_dict()
            if hasattr(habit_streaks_edited_record, "to_dict")
            else vars(habit_streaks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habit_streaks_edited_record": habit_streaks_edited_record},
    }
    return res


async def delete_habit_streaks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HabitStreaks)
    query = query.filter(and_(models.HabitStreaks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        habit_streaks_deleted = record_to_delete.to_dict()
    else:
        habit_streaks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habit_streaks_deleted": habit_streaks_deleted},
    }
    return res


async def post_check_ins(
    request: Request,
    db: Session,
    raw_data: schemas.PostCheckIns,
):
    habit_id: Union[int, float] = raw_data.habit_id
    checked_in_date_dt: str = convert_to_datetime(raw_data.checked_in_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "habit_id": habit_id,
        "created_at_dt": created_at_dt,
        "checked_in_date_dt": checked_in_date_dt,
    }
    new_check_ins = models.CheckIns(**record_to_be_added)
    db.add(new_check_ins)
    db.commit()
    db.refresh(new_check_ins)
    check_ins_inserted_record = new_check_ins.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"check_ins_inserted_record": check_ins_inserted_record},
    }
    return res


async def put_check_ins_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCheckInsId,
):
    id: str = raw_data.id
    habit_id: Union[int, float] = raw_data.habit_id
    checked_in_date_dt: str = convert_to_datetime(raw_data.checked_in_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.CheckIns)
    query = query.filter(and_(models.CheckIns.id == id))
    check_ins_edited_record = query.first()

    if check_ins_edited_record:
        for key, value in {
            "id": id,
            "habit_id": habit_id,
            "created_at_dt": created_at_dt,
            "checked_in_date_dt": checked_in_date_dt,
        }.items():
            setattr(check_ins_edited_record, key, value)

        db.commit()

        db.refresh(check_ins_edited_record)

        check_ins_edited_record = (
            check_ins_edited_record.to_dict()
            if hasattr(check_ins_edited_record, "to_dict")
            else vars(check_ins_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"check_ins_edited_record": check_ins_edited_record},
    }
    return res


async def delete_check_ins_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CheckIns)
    query = query.filter(and_(models.CheckIns.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        check_ins_deleted = record_to_delete.to_dict()
    else:
        check_ins_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"check_ins_deleted": check_ins_deleted},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJheXVzaC5zb3RpQG1heXNvbi5kZXYiLCAidXNlcl9pZCI6ICJkMGI0YTIzOGRhODI0ZDY0YTUxMWZjYjE0OTYxM2UzMSIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTEyIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIxIiwgInVzZXJfbmFtZSI6ICJheXVzaDEyMzQiLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODQxMzQ4ODYsICJleHBpcnlfdGltZSI6IDE3ODQxMzQ4ODZ9PeKBoUqWlNj0eUk5hvr15B93WpYleRCcSmcb-r9eC2kX9s2tVzhFMpG2cPVYbrHTgSxGaSgULy-kgZKABWUaDw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_4f6451e29b974695bb4d4f8ba4470564",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_habits_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutHabitsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    gradient_theme: str = raw_data.gradient_theme
    schedule_type: str = raw_data.schedule_type
    custom_days: str = raw_data.custom_days
    is_archived: Union[int, float] = raw_data.is_archived
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Habits)
    query = query.filter(and_(models.Habits.id == id))
    habits_edited_record = query.first()

    if habits_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "user_id": user_id,
            "sort_order": sort_order,
            "custom_days": custom_days,
            "is_archived": is_archived,
            "created_at_dt": created_at_dt,
            "schedule_type": schedule_type,
            "gradient_theme": gradient_theme,
        }.items():
            setattr(habits_edited_record, key, value)

        db.commit()

        db.refresh(habits_edited_record)

        habits_edited_record = (
            habits_edited_record.to_dict()
            if hasattr(habits_edited_record, "to_dict")
            else vars(habits_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habits_edited_record": habits_edited_record},
    }
    return res


async def delete_habits_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Habits)
    query = query.filter(and_(models.Habits.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        habits_deleted = record_to_delete.to_dict()
    else:
        habits_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"habits_deleted": habits_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
