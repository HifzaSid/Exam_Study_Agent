from pydantic import BaseModel, Field

class Topic(BaseModel):
    name: str
    subject: str
    unit: str
    difficulty: int = Field(ge=1, le=5)
    importance: int = Field(ge=1, le=5)
    est_hours: float = Field(ge=0.5, le=15)

class TopicList(BaseModel):
    topics: list[Topic]

from pydantic import field_validator

class Question(BaseModel):
    question: str
    options: list[str]
    answer: int = Field(ge=0, le=3)
    explanation: str

    @field_validator("options")
    @classmethod
    def four_options(cls, v):
        if len(v) != 4:
            raise ValueError("need exactly 4 options")
        return v

class Quiz(BaseModel):
    questions: list[Question]