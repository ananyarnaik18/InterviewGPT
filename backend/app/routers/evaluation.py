from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.interview import AnswerEvaluation, InterviewAnswer
from app.models.user import User
from app.routers.interview import _serialize_evaluation
from app.schemas.interview import AnswerEvaluationSchema

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


@router.get("/{answer_id}", response_model=AnswerEvaluationSchema)
def get_answer_evaluation(
    answer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    answer = (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.id == answer_id, InterviewAnswer.user_id == current_user.id)
        .first()
    )
    if not answer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Answer not found.")

    evaluation = (
        db.query(AnswerEvaluation).filter(AnswerEvaluation.answer_id == answer.id).first()
    )
    if not evaluation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found.")

    return _serialize_evaluation(evaluation)
