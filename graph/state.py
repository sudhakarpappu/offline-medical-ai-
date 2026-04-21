from typing import TypedDict, Optional

class MedicalState(TypedDict):
    input: str
    context: Optional[str]
    response: Optional[str]
