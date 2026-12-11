from typing import Optional

from pydantic import BaseModel, Field, model_validator


class QuestionOptionIn(BaseModel):
    option_code: str = Field(pattern="^[A-F]$")
    option_text: str = Field(min_length=1, max_length=500)
    is_correct: bool = False


class QuestionIn(BaseModel):
    question_type: str = Field(default="multiple_choice", pattern="^(multiple_choice|true_false)$")
    question_text: str = Field(min_length=1, max_length=2000)
    explanation: Optional[str] = Field(default=None, max_length=2000)
    timer_seconds: int = Field(default=20, ge=5, le=300)
    points: int = Field(default=1000, ge=100, le=10000)
    options: list[QuestionOptionIn]

    @model_validator(mode="after")
    def validate_options(self) -> "QuestionIn":
        if self.question_type == "true_false":
            if len(self.options) != 2:
                raise ValueError("True/false questions must have exactly 2 options")
        else:
            if not (2 <= len(self.options) <= 6):
                raise ValueError("Multiple-choice questions must have between 2 and 6 options")

        codes = [o.option_code for o in self.options]
        if len(set(codes)) != len(codes):
            raise ValueError("Option codes must be unique within a question")

        correct_count = sum(1 for o in self.options if o.is_correct)
        if correct_count != 1:
            raise ValueError("Each question must have exactly one correct option")
        return self


class QuestionUpdateIn(BaseModel):
    question_type: Optional[str] = Field(
        default=None, pattern="^(multiple_choice|true_false)$"
    )
    question_text: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    explanation: Optional[str] = Field(default=None, max_length=2000)
    timer_seconds: Optional[int] = Field(default=None, ge=5, le=300)
    points: Optional[int] = Field(default=None, ge=100, le=10000)
    options: Optional[list[QuestionOptionIn]] = None


class ReorderQuestionsIn(BaseModel):
    question_ids: list[str]


class QuizCreateIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    subject: str = Field(default="General", min_length=1, max_length=100)
    category: str = Field(default="General", min_length=1, max_length=100)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    language: str = Field(default="en", min_length=2, max_length=16)
    visibility: str = Field(default="private", pattern="^(private|unlisted)$")
    cover_image_url: Optional[str] = Field(default=None, max_length=500)
    default_timer_seconds: int = Field(default=20, ge=5, le=300)
    default_points: int = Field(default=1000, ge=100, le=10000)


class QuizUpdateIn(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    subject: Optional[str] = Field(default=None, min_length=1, max_length=100)
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    difficulty: Optional[str] = Field(default=None, pattern="^(easy|medium|hard)$")
    language: Optional[str] = Field(default=None, min_length=2, max_length=16)
    visibility: Optional[str] = Field(default=None, pattern="^(private|unlisted)$")
    cover_image_url: Optional[str] = Field(default=None, max_length=500)
    default_timer_seconds: Optional[int] = Field(default=None, ge=5, le=300)
    default_points: Optional[int] = Field(default=None, ge=100, le=10000)
