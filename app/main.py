import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.adapters.encoder import MiniLMEncoder, TextEncoder
from app.adapters.local_llm import ChatCompletionsClient, LocalChatCompletionsClient
from app.adapters.spam_filters import ClassifierSpamFilter, LLMSpamFilter
from app.api.feed import router as feed_router
from app.api.funnyfy import router as funnyfy_router
from app.api.moderation import router as moderation_router
from app.api.posts import router as posts_router
from app.api.search import router as search_router
from app.api.social import router as social_router
from app.api.users import router as users_router
from app.adapters.local_llm import ChatCompletionsClient, LocalChatCompletionsClient
from app.adapters.spam_filters import ClassifierSpamFilter, LLMSpamFilter
from app.config import Settings
from app.db.database import init_db
from app.learned import load_model
from app.moderation import SpamFilter
from app.repositories.posts import list_posts
from app.services.funnyfy import FunnyfyService
from app.services.search import SearchIndex

logger = logging.getLogger(__name__)


def create_app(
    *,
    encoder: TextEncoder | None = None,
    settings: Settings | None = None,
    classifier_filter: SpamFilter | None = None,
    llm_spam_filter: SpamFilter | None = None,
    llm_client: ChatCompletionsClient | None = None,
) -> FastAPI:
    resolved_settings = settings if settings is not None else Settings.from_env()
    resolved_llm_client = (
        llm_client
        if llm_client is not None
        else LocalChatCompletionsClient(resolved_settings.llm_url)
    )
    resolved_classifier = (
        classifier_filter if classifier_filter is not None else ClassifierSpamFilter()
    )
    resolved_llm_filter = (
        llm_spam_filter
        if llm_spam_filter is not None
        else LLMSpamFilter(
            resolved_llm_client,
            resolved_settings.llm_model,
            resolved_settings.llm_timeout_seconds,
        )
    )
    active_filters: dict[str, SpamFilter | None] = {
        "classifier": resolved_classifier,
        "llm": resolved_llm_filter,
        "off": None,
    }

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db()
        resolved = encoder if encoder is not None else MiniLMEncoder()
        app.state.encoder = resolved
        app.state.search_index = SearchIndex.build(list_posts(), resolved)
        try:
            app.state.learned_model = load_model()
        except FileNotFoundError:
            app.state.learned_model = None
            logger.warning("Learned feed is unavailable: model file is missing.")
        app.state.classifier_filter = resolved_classifier
        app.state.llm_spam_filter = resolved_llm_filter
        app.state.active_spam_filter = active_filters[resolved_settings.spam_filter]
        app.state.funnyfy_service = FunnyfyService(
            resolved_llm_client,
            resolved_settings.llm_model,
            resolved_settings.llm_timeout_seconds,
        )
        yield

    application = FastAPI(title="InstaKill", lifespan=lifespan)
    application.include_router(search_router)
    application.include_router(feed_router)
    application.include_router(users_router)
    application.include_router(posts_router)
    application.include_router(social_router)
    application.include_router(funnyfy_router)
    application.include_router(moderation_router)

    @application.get("/")
    def root() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    @application.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return application


app = create_app()
