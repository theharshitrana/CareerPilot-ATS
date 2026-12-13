from pathlib import Path
from tempfile import TemporaryDirectory
from app.services.skill_extractor import extract_skill_details
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.resume_parser import (
    extract_text,
    analyze_resume_text
)

from app.services.skill_extractor import (
    extract_skill_details
)


router = APIRouter()




@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):

    allowed_extensions = {".pdf", ".docx"}

    extension = Path(
        file.filename or ""
    ).suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX resumes are supported."
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    temp = TemporaryDirectory()
    file_path = Path(temp.name) / ("resume" + extension)

    try:

        content = await file.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(413, "Resume exceeds 10 MB.")

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded resume is empty."
            )

        file_path.write_bytes(content)

        # Extract resume text
        resume_text = extract_text(
            str(file_path)
        )

        if not resume_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from the resume."
            )

        # Resume structure analysis
        analysis = analyze_resume_text(
            resume_text
        )

        # Automatic skill detection
        skill_details = extract_skill_details(
            resume_text
        )

        # Add skills to analysis
        analysis.update(
            skill_details
        )

        return {
            "success": True,

            "filename": file.filename,

            "text_length": len(
                resume_text
            ),

            "analysis": analysis
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=400,
            detail="Unable to read this document."
        )
    finally:
        temp.cleanup()
        await file.close()
