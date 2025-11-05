from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
import io

app = FastAPI(title="Student Records Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STORE: Optional[pd.DataFrame] = None

REQUIRED_COLUMNS = {
    "ID": ["id", "student_id", "roll", "roll_no", "studentid"],
    "Name": ["name", "student_name", "full_name"],
    "Class": ["class", "grade", "section", "std"],
}

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    cols = {c: c.strip().lower() for c in df.columns}
    df = df.rename(columns=cols)
    mapping = {}
    for target, candidates in REQUIRED_COLUMNS.items():
        found = None
        for c in candidates:
            if c in df.columns:
                found = c
                break
        if not found:
            for col in df.columns:
                if target.lower() in col.lower():
                    found = col
                    break
        if not found:
            raise HTTPException(status_code=400, detail=f"Missing required column for {target}")
        mapping[found] = target
    df = df.rename(columns=mapping)
    for req in ["ID", "Name", "Class"]:
        if req not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing {req} column")
    return df

class StudentResponse(BaseModel):
    total: int
    students: List[dict]

@app.post("/upload", response_model=StudentResponse)
async def upload_excel(file: UploadFile = File(...)):
    global STORE
    if not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="Please upload an Excel file (.xlsx or .xls)")
    content = await file.read()
    try:
        df = pd.read_excel(io.BytesIO(content))
        df = normalize_columns(df)
        df["ID"] = df["ID"].astype(str).str.strip()
        df["Name"] = df["Name"].astype(str).str.strip()
        df["Class"] = df["Class"].astype(str).str.strip()
        df = df.sort_values(by=["ID"], kind="stable").reset_index(drop=True)
        STORE = df
        return {"total": len(df), "students": df.to_dict(orient="records")}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/students", response_model=StudentResponse)
def list_students(q: Optional[str] = None, class_filter: Optional[str] = None, sort_by: Optional[str] = "ID", sort_dir: Optional[str] = "asc"):
    if STORE is None:
        raise HTTPException(status_code=409, detail="No data uploaded yet. Use /upload first.")
    df = STORE.copy()
    if class_filter:
        df = df[df["Class"].str.casefold() == class_filter.casefold()]
    if q:
        q_norm = q.strip().casefold()
        df = df[df["ID"].str.casefold().str.contains(q_norm) | df["Name"].str.casefold().str.contains(q_norm)]
    ascending = sort_dir.lower() != "desc"
    df = df.sort_values(by=[sort_by], ascending=ascending, kind="stable")
    return {"total": len(df), "students": df.to_dict(orient="records")}

@app.post("/reset")
def reset_store():
    global STORE
    STORE = None
    return {"ok": True}
