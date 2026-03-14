from fastapi import APIRouter, HTTPException
from typing import List
from uuid import UUID

from models.schemas import ScriptCreate, ScriptUpdate, ScriptResponse
from services.supabase_service import SupabaseService

router = APIRouter(prefix="/api/scripts", tags=["scripts"])
supabase_service = SupabaseService()


@router.get("", response_model=List[ScriptResponse])
async def get_scripts():
    scripts = supabase_service.get_all_scripts()
    return scripts


@router.get("/{script_id}", response_model=ScriptResponse)
async def get_script(script_id: str):
    script = supabase_service.get_script_by_id(script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return script


@router.post("", response_model=ScriptResponse)
async def create_script(script: ScriptCreate):
    data = script.model_dump()
    result = supabase_service.create_script(data)
    return result


@router.put("/{script_id}", response_model=ScriptResponse)
async def update_script(script_id: str, script: ScriptUpdate):
    data = script.model_dump(exclude_unset=True)
    result = supabase_service.update_script(script_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Script not found")
    return result


@router.delete("/{script_id}")
async def delete_script(script_id: str):
    success = supabase_service.delete_script(script_id)
    if not success:
        raise HTTPException(status_code=404, detail="Script not found")
    return {"message": "Script deleted successfully"}
