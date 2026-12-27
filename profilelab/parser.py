import json
import re

try:
    from langchain_core.output_parsers import PydanticOutputParser
except ModuleNotFoundError as exc:
    if exc.name != "langchain_core":
        raise
    PydanticOutputParser = None
from pydantic import BaseModel, ConfigDict


class Education(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    degree: str
    institution: str
    year: int


class Experience(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    role: str
    company: str
    years: str


class CandidateProfile(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    full_name: str
    email: str
    education: list[Education]
    skills: list[str]
    experience: list[Experience]


output_parser = PydanticOutputParser(pydantic_object=CandidateProfile) if PydanticOutputParser else None


def validate_profile(data: str) -> CandidateProfile:
    if output_parser:
        return output_parser.parse(data)
    return CandidateProfile.model_validate_json(data)

EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
SECTION = re.compile(r"(Education|Skills|Experience)\s*:\s*(.*)", re.IGNORECASE)
JOB = re.compile(r"(?P<role>.+?)\s+at\s+(?P<company>.+)\s+\((?P<years>[^()]+)\)")


def extract_profile_json(resume_text: str) -> str:
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Enter a résumé snippet.")

    header = lines[0]
    email = EMAIL.search(header)
    if email is None or header[email.end():].strip():
        raise ValueError("Put the candidate's name and email on the first line.")
    full_name = header[:email.start()].rstrip(" -–—|,")
    if not full_name:
        raise ValueError("Enter the candidate's full name before the email.")

    sections = {"education": [], "skills": [], "experience": []}
    section = None
    for line in lines[1:]:
        heading = SECTION.fullmatch(line)
        if heading:
            section = heading[1].lower()
            line = heading[2]
        if section is None:
            raise ValueError(f"Expected an Education, Skills, or Experience heading: {line}")
        entry = re.sub(r"^[-–—•]\s*", "", line).strip()
        if entry:
            sections[section].append(entry)

    education = []
    for line in sections["education"]:
        for entry in line.split(";"):
            if not entry.strip():
                continue
            parts = [part.strip() for part in entry.rsplit(",", 2)]
            if len(parts) != 3 or not all(parts) or not re.fullmatch(r"\d{4}", parts[2]):
                raise ValueError(f"Expected an education entry as Degree, Institution, Year: {entry}")
            degree, institution, year = parts
            education.append({"degree": degree, "institution": institution, "year": int(year)})

    skills = [skill.strip() for line in sections["skills"] for skill in line.split(",") if skill.strip()]

    experience = []
    for entry in sections["experience"]:
        job = JOB.fullmatch(entry)
        if job is None:
            raise ValueError(f"Expected an experience entry as Role at Company (Years): {entry}")
        experience.append(job.groupdict())

    return json.dumps(
        {
            "full_name": full_name,
            "email": email.group(),
            "education": education,
            "skills": skills,
            "experience": experience,
        },
        ensure_ascii=False,
    )


def parse_resume(resume_text: str) -> CandidateProfile:
    return validate_profile(extract_profile_json(resume_text))

from io import BytesIO


CV_HEADINGS = {
    "education": "education",
    "skills": "skills",
    "technical skills": "skills",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "summary": "other",
    "professional summary": "other",
    "projects": "other",
    "languages": "other",
    "certifications": "other",
}
DATE = r"(?:[A-Za-z]{3,9}\.?\s+)?(?:19|20)\d{2}"
DATE_RANGE = re.compile(rf"(?P<dates>{DATE}\s*(?:[-–—]|\bto\b)\s*(?:{DATE}|Present|Current))$", re.I)
GRADUATION_YEAR = re.compile(r"\b(?:19|20)\d{2}$")
ROLE_COMPANY = re.compile(r"\s+(?:[-–—]|at)\s+|[–—]")


def parse_cv_text(text: str) -> CandidateProfile:
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("The CV contains no extractable text. For a scanned PDF, use OCR first.")

    first_email = EMAIL.search(lines[0])
    if (
        first_email and first_email.start() > 0
        and not lines[0][first_email.end():].strip()
        and any(SECTION.fullmatch(line) for line in lines[1:])
    ):
        return parse_resume("\n".join(lines))

    contact = []
    sections = {"education": [], "skills": [], "experience": []}
    section = None
    for line in lines:
        heading = CV_HEADINGS.get(line.rstrip(":").strip().casefold())
        if heading:
            section = heading
        elif section is None:
            contact.append(line)
        elif section in sections:
            sections[section].append(line)

    email = re.search(r"[\w.!#$%&'*+/=?^`{|}~-]+@[\w.-]+\.[A-Za-z]{2,}", " ".join(contact))
    if not contact or email is None:
        raise ValueError("Add the candidate's name and email above the CV section headings.")
    full_name = contact[0].split(email.group(), 1)[0].rstrip(" -–—|,")
    if not full_name:
        raise ValueError("Put the candidate's name above the email.")

    skill_groups = []
    for line in sections["skills"]:
        label, separator, value = line.lstrip("• ").partition(":")
        if separator or not skill_groups or line.startswith("•"):
            skill_groups.append(value.strip() if separator else label)
        else:
            skill_groups[-1] += " " + line
    skills = list(dict.fromkeys(
        skill.strip() for group in skill_groups for skill in re.split(r"[,;]", group) if skill.strip()
    ))

    experience = []
    for line in sections["experience"]:
        job = JOB.fullmatch(line.lstrip("• "))
        if job:
            experience.append(job.groupdict())
            continue
        dates = DATE_RANGE.search(line)
        if dates and not line.startswith("•"):
            role_company = ROLE_COMPANY.split(line[:dates.start()].rstrip(" ,|"), maxsplit=1)
            if len(role_company) == 2 and all(role_company):
                role, company = role_company
                experience.append({"role": role, "company": company, "years": dates["dates"]})

    education = []
    dated_institution = None
    for line in sections["education"]:
        if dated_institution:
            institution, year = dated_institution
            education.append({"degree": line, "institution": institution, "year": year})
            dated_institution = None
            continue
        dates = DATE_RANGE.search(line)
        year = GRADUATION_YEAR.search(line)
        if year:
            institution = line[:dates.start() if dates else year.start()].rstrip(" ,|–—-")
            if institution:
                dated_institution = institution, int(year.group())

    for label, entries in (("education", education), ("skills", skills), ("experience", experience)):
        if sections[label] and not entries:
            raise ValueError(f"Could not read the CV's {label} entries. Use the lab's text format for that CV.")

    if not any((education, skills, experience)):
        raise ValueError("Add recognizable Education, Skills, or Experience headings, or use the lab's text format.")

    return validate_profile(json.dumps({
        "full_name": full_name,
        "email": email.group(),
        "education": education,
        "skills": skills,
        "experience": experience,
    }, ensure_ascii=False))


def parse_resume_pdf(pdf_bytes: bytes) -> CandidateProfile:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        if reader.is_encrypted or len(reader.pages) > 20:
            raise ValueError("Use an unencrypted PDF with up to 20 pages.")
        text = "\n".join(page.extract_text(extraction_mode="layout") or "" for page in reader.pages)
    except PdfReadError as error:
        raise ValueError("Could not read this PDF. Export a new PDF or paste the résumé text.") from error
    return parse_cv_text(text)
