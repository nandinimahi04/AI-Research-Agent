
import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError

from api.dependencies import (
    enforce_rate_limit,
    get_research_agent,
    verify_api_key,
)
from api.schemas import ResearchRequest, ResearchResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/research",
    tags=["Research"],
    dependencies=[
        Depends(verify_api_key),
        Depends(enforce_rate_limit),
    ],
)


@router.post(
    "",
    response_model=ResearchResponse,
    status_code=status.HTTP_200_OK,
)
def conduct_research(
    request: ResearchRequest,
    research_agent: Callable = Depends(get_research_agent),
):
    try:
        result = research_agent(
            user_task=request.task,
            max_iterations=request.max_iterations,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except RuntimeError as error:
        logger.exception("Research service execution failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The research service could not complete the request.",
        ) from error

    except Exception as error:
        logger.exception("Unexpected error during research execution")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing the research request.",
        ) from error

    try:
        return ResearchResponse.model_validate(result)

    except (ValidationError, TypeError, ValueError) as error:
        logger.exception("Research service returned an invalid response")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The research service returned an invalid response.",
        ) from error
