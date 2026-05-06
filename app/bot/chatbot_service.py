from app.bot.encryption_service import EncryptionService
from app.bot.cache_manager import ChatbotCacheManager
from app.bot.query_logger import QueryLogger
from app.bot.sql_validator import SQLValidator
import logging
import os
import json
import decimal
import aiohttp
import asyncio
import time
from datetime import datetime
import boto3
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from typing import Optional, List, Dict
from uuid import UUID, uuid4
import sys
from contextlib import AsyncExitStack
from app.infrastructure.cache.redis_cache_service import RedisCacheService
from app.infrastructure.persistence.redis_chat_repository import RedisChatRepository
from app.domain.chatbot.types import ChatSession, ChatMessage
from app.bot.forecast_service import ForecastService
from app.bot.masking_service import MaskingService
import random
import hashlib


# Global singleton instance forpersistent use across requests
_chatbot_service_instance: Optional['ChatbotService'] = None
_chatbot_service_lock = asyncio.Lock()


async def get_chatbot_service_instance(
    db_url: Optional[str] = None,
    redis_service: Optional[RedisCacheService] = None,
    aws_access_key_id: Optional[str] = None,
    aws_secret_access_key: Optional[str] = None,
    aws_region: str = "us-east-1",
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0",
    nvidia_api_key: Optional[str] = None,
    nvidia_nim_url: Optional[str] = None,
    project_id: str = "accuron-be"
) -> 'ChatbotService':
    """Module-level singleton getter to avoid DI recursion issues."""
    global _chatbot_service_instance
    if _chatbot_service_instance is None:
        async with _chatbot_service_lock:
            if _chatbot_service_instance is None:
                instance = ChatbotService(
                    db_url=db_url,
                    redis_service=redis_service,
                    aws_access_key_id=aws_access_key_id,
                    aws_secret_access_key=aws_secret_access_key,
                    aws_region=aws_region,
                    bedrock_model_id=bedrock_model_id,
                    nvidia_api_key=nvidia_api_key,
                    nvidia_nim_url=nvidia_nim_url,
                    project_id=project_id
                )
                _chatbot_service_instance = instance
    return _chatbot_service_instance


async def close_chatbot_service_instance():
    """Close the global singleton instance if it exists."""
    global _chatbot_service_instance
    if _chatbot_service_instance:
        async with _chatbot_service_lock:
            if _chatbot_service_instance:
                await _chatbot_service_instance.close()
                _chatbot_service_instance = None
                logger.info("Global ChatbotService instance closed")

logger = logging.getLogger(__name__)

# List of allowed tables (27 tables - removed aprima_charge_analysis and aprima_report_lists)
ALLOWED_TABLES = {
    "aprima_appointment",
    "aprima_appointmnet_telehealth_participant",
    "aprima_hl7_message",
    "aprima_hl7_partner",
    "aprima_immunization_history",
    "aprima_list_appointment_status",
    "aprima_list_appointment_type",
    "aprima_list_diagnosis",
    "aprima_list_medication",
    "aprima_list_procedure",
    "aprima_list_procedure_modifier",
    "aprima_list_procedure_service_type",
    "aprima_list_service_site",
    "aprima_list_service_site_type",
    "aprima_list_visit_type",
    "aprima_message_hl7",
    "aprima_message_vaccine_administration",
    "aprima_patient",
    "aprima_provider",
    "aprima_provider_directory",
    "aprima_recurring_appointment",
    "aprima_visit",
    "aprima_visit_diagnosis",
    "aprima_visit_hpi",
    "aprima_visit_procedure",
    "aprima_waiting_list",
    "aprima_waiting_list_details"
}

class ChatbotService:
    """
    Service to handle chatbot queries using MCP and Nvidia Nim.
    
    Features:
    - Dynamic schema fetching from MCP
    - SQL and result caching with Redis
    - Conversational history with context
    - Query history logging
    - SQL injection prevention
    - PII/PHI masking
    """

    def __init__(
        self, 
        db_url: Optional[str] = None, 
        redis_service: Optional[RedisCacheService] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        aws_region: str = "us-east-1",
        bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0",
        nvidia_api_key: Optional[str] = None,
        nvidia_nim_url: Optional[str] = None,
        project_id: str = "accuron-be"
    ):
        """
        Initialize the chatbot service.
        
        Args:
            db_url: Database URL for MCP connection
            redis_service: Optional Redis service for caching/logging
            aws_access_key_id: AWS access key ID for Bedrock
            aws_secret_access_key: AWS secret access key for Bedrock
            aws_region: AWS region for Bedrock
            bedrock_model_id: Bedrock model ID
        """
        self._db_url = db_url
        self._aws_access_key_id = aws_access_key_id
        self._aws_secret_access_key = aws_secret_access_key
        self._aws_region = aws_region
        self._bedrock_model_id = bedrock_model_id
        self._nvidia_api_key = nvidia_api_key
        self._nvidia_nim_url = nvidia_nim_url or "https://integrate.api.nvidia.com/v1/chat/completions"
        self._project_id = project_id
                                                                                                                                                                                                                                    
        self._schema_cache: Optional[str] = None
        self._schema_cache_raw: list = []
        self._known_tables: list = []
        
        # Initialize cache and logger if Redis available
        if redis_service:
            self.cache_manager = ChatbotCacheManager(redis_service)
            self.query_logger = QueryLogger(redis_service)
            self.chat_repository = RedisChatRepository(redis_service)
        else:
            self.cache_manager = None
            self.query_logger = None
            self.chat_repository = None
            logger.warning("Redis service not provided - caching, logging, and chat history disabled")
        
        # Initialize SQL validator
        self.sql_validator = SQLValidator()


        # Initialize Forecast Service
        self.forecast_service = ForecastService(self)
        
        # Lifecycle management for persistent sessions
        self._exit_stack = AsyncExitStack()
        self._mcp_session: Optional[ClientSession] = None
        self._http_session: Optional[aiohttp.ClientSession] = None
        
        # Persistent Bedrock client
        self._bedrock_client = None
        if self._aws_access_key_id and self._aws_secret_access_key:
            try:
                from botocore.config import Config
                
                # Add 60s read timeout
                config = Config(read_timeout=60, connect_timeout=10, retries={'max_attempts': 2})
                
                self._bedrock_client = boto3.client(
                    service_name='bedrock-runtime',
                    region_name=self._aws_region,
                    aws_access_key_id=self._aws_access_key_id,
                    aws_secret_access_key=self._aws_secret_access_key,
                    config=config
                )
                logger.info("Bedrock client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Bedrock client: {e}")

    async def initialize(self):
        """Pre-initialize persistent resources."""
        try:
            # We initialize these to ensure they are started in the lifespan task context
            await self._get_http_session()
            await self._get_mcp_session()
            logger.info("ChatbotService initialized successfully")
        except Exception as e:
            logger.error(f"ChatbotService initialization failed: {e}")
            # Don't raise, we can try again on first request or handle failure gracefully

    async def close(self):
        """Clean up persistent resources."""
        await self._exit_stack.aclose()
        self._mcp_session = None
        self._http_session = None
        logger.info("ChatbotService resources closed")

    async def _get_http_session(self) -> aiohttp.ClientSession:
        """Get or initialize the persistent HTTP session."""
        if self._http_session is None:
            self._http_session = await self._exit_stack.enter_async_context(aiohttp.ClientSession())
            logger.info("Persistent HTTP session initialized")
        return self._http_session

    async def _get_mcp_session(self) -> ClientSession:
        """Get or initialize the persistent MCP session."""
        if self._mcp_session is not None:
            return self._mcp_session
            
        logger.info("Starting persistent MCP session")
        db_url = self._db_url or os.getenv("DATABASE_URL")
        mcp_server_script = os.path.join(os.path.dirname(__file__), "mcp_server.py")
        
        env = os.environ.copy()
        if db_url:
            env["DATABASE_URL"] = db_url

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[mcp_server_script],
            env=env
        )
        
        try:
            read_write = await self._exit_stack.enter_async_context(stdio_client(server_params))
            read, write = read_write
            mcp_session = await self._exit_stack.enter_async_context(ClientSession(read, write))
            await mcp_session.initialize()
            self._mcp_session = mcp_session
            logger.info("MCP session initialized and ready")
            return mcp_session
        except Exception as e:
            logger.error(f"Failed to start persistent MCP session: {e}")
            self._mcp_session = None
            raise

    def _reset_mcp_session(self):
        """Mark the MCP session for restart on next use."""
        self._mcp_session = None
        logger.warning("MCP session reset requested (will restart on next use)")

    async def process_query(
        self, 
        user_query: str,
        chat_id: Optional[UUID] = None,
        query_id: Optional[UUID] = None,
        user_id: Optional[str] = None
    ) -> dict:
        """
        Process the user query with full pipeline.
        """
        if not query_id:
            query_id = uuid4()
            
        start_time = time.perf_counter()
        generated_sql = None
        success = False
        result_count = None
        error_msg = None
        response_text_str = None
        
        # 0. Check for Schema Refresh Command
        if user_query and any(cmd in user_query.lower() for cmd in ["refresh schema", "update tables", "reload tables"]):
            logger.info("Manual schema refresh requested by user")
            # Clear in-memory cache
            self._schema_cache = None
            self._schema_cache_raw = []
            
            # Clear Redis cache
            if self.cache_manager:
                await self.cache_manager.clear_schema()
                
            return {
                "query": user_query,
                "response_text": "✅ Schema cache cleared! I will fetch the latest database tables for your next query.",
                "count": 0,
                "chat_id": str(chat_id) if chat_id else None,
                "query_id": str(query_id) if query_id else None
            }
        
        # Session and message tracking
        session: Optional[ChatSession] = None
        message: Optional[ChatMessage] = None
        is_update = False
        
        try:
            # 1. Load or create session
            if self.chat_repository:
                if chat_id:
                    session = await self.chat_repository.get_session(chat_id)
                    if not session:
                        logger.warning(f"Session {chat_id} not found, creating new session")
                        session = await self.chat_repository.create_session(chat_id, user_id=user_id)
                else:
                    # Create new session
                    session = await self.chat_repository.create_session(user_id=user_id)
                    chat_id = session.chat_id
                
                logger.info(f"Using session {chat_id} with {len(session.messages)} messages")
            
            # 2. Check if this is an update to an existing message
            if self.chat_repository and session and query_id:
                existing_message = session.get_message(query_id)
                if existing_message:
                    is_update = True
                    logger.info(f"Updating existing message {query_id}")
            
            # 3. Build context from session history (reduced to 3 messages for performance)
            context_str = ""
            if session and len(session.messages) > 0:
                context_str = session.get_context_for_ai(max_messages=3)
                logger.info(f"Including context from {min(3, len(session.messages))} previous messages")
            # 1. Detect if this is a forecast intent
            forecast_extraction = {"intent": "query"}
            forecast_keywords = ["forecast", "predict", "projection", "load", "trend", "coming", "next"]
            if any(kw in user_query.lower() for kw in forecast_keywords):
                forecast_extraction = await self.forecast_service.detect_intent(user_query)
            
            if forecast_extraction.get("intent") == "forecast":
                logger.info(f"Forecast intent detected for metric: {forecast_extraction.get('metric')}")
                
                # Forecasting now requires dynamic schema access
                try:
                    mcp_session = await self._get_mcp_session()
                    schema_context = await self._get_schema_from_mcp(mcp_session)
                    
                    if not schema_context:
                        logger.warning("Could not fetch schema for forecast")
                        # You might handle this gracefully or let forecast_service handle it
                    
                    forecast_results = await self.forecast_service.run_forecast_engine(
                        forecast_extraction, 
                        mcp_session, 
                        schema_context
                    )
                except Exception as e:
                    logger.error(f"Error preparing forecast environment: {e}")
                    forecast_results = {"error": f"Technical error during forecast preparation: {str(e)}"}

                explanation = await self.forecast_service.explain_and_advise(user_query, forecast_results)
                
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                
                # Create message in session
                if self.chat_repository and session:
                    message = ChatMessage(
                        user_query=user_query,
                        generated_sql=None,
                        response_text=explanation,
                        success=not forecast_results.get("error"),
                        execution_time_ms=execution_time_ms
                    )
                    await self.chat_repository.add_message(chat_id, message)
                    query_id = message.query_id
                    
                    # Auto-update title if it's a new session (first message)
                    if len(session.messages) <= 1:
                        asyncio.create_task(self._update_session_title(chat_id, user_query))

                return {
                    "query": user_query,
                    "response_text": explanation,
                    "results": [],
                    "count": 0,
                    "is_forecast": True,
                    "forecast_results": forecast_results,
                    "chat_id": str(chat_id) if chat_id else None,
                    "query_id": str(query_id) if query_id else None
                }

            # 2. Check SQL cache
            if self.cache_manager:
                cached_sql = await self.cache_manager.get_sql(user_query)
                if cached_sql:
                    generated_sql = cached_sql
                    logger.info("Using cached SQL")
            
            # 2. Connect to MCP Server
            db_url = self._db_url or os.getenv("DATABASE_URL")
            if not db_url:
                logger.error("Database URL not provided or found in environment")
                error_msg = "Database configuration error"
                return {
                    "error": "Database configuration error",
                    "details": "Database URL not configured. Please check your settings."
                }

            try:
                mcp_session = await self._get_mcp_session()
                try:
                    tools = await mcp_session.list_tools()
                    logger.info(f"Available MCP tools: {[t.name for t in tools.tools]}")
                except Exception as e:
                    logger.warning(f"MCP session potentially stale, retrying once: {e}")
                    self._reset_mcp_session()
                    mcp_session = await self._get_mcp_session()
                    tools = await mcp_session.list_tools()

                # 3. Get schema and generate SQL if not cached
                schema_context = None
                if not generated_sql:
                    schema_context = await self._get_schema_from_mcp(mcp_session)
                    if not schema_context:
                        logger.warning("Could not fetch schema from MCP")
                        error_msg = "Schema fetch failed"
                        return {
                            "error": "Schema fetch failed",
                            "details": error_msg
                        }

                    if context_str:
                        schema_context = f"{schema_context}\n\nPrevious conversation:\n{context_str}\n"
                    
                    # ---- FORECAST DETECTION ----
                    forecast_extraction = {"intent": "query"}
                    forecast_keywords = ["forecast", "predict", "projection", "load", "trend", "coming", "next"]
                    if any(kw in user_query.lower() for kw in forecast_keywords):
                        forecast_extraction = await self.forecast_service.detect_intent(user_query)
                    
                    if forecast_extraction.get("intent") == "forecast":
                        logger.info(f"Forecast intent detected for metric: {forecast_extraction.get('metric')}")
                        forecast_results = await self.forecast_service.run_forecast_engine(
                            forecast_extraction,
                            mcp_session=mcp_session,
                            schema_context=schema_context
                        )
                        explanation = await self.forecast_service.explain_and_advise(user_query, forecast_results)
                        
                        execution_time_ms = (time.perf_counter() - start_time) * 1000
                        success = not forecast_results.get("error")
                        
                        # Create message in session
                        if self.chat_repository and session:
                            message = ChatMessage(
                                user_query=user_query,
                                generated_sql=None,
                                response_text=explanation,
                                success=success,
                                execution_time_ms=execution_time_ms
                            )
                            await self.chat_repository.add_message(chat_id, message)
                            query_id = message.query_id

                            # Auto-update title if it's a new session (first message)
                            if len(session.messages) <= 1:
                                asyncio.create_task(self._update_session_title(chat_id, user_query))

                        return {
                            "query": user_query,
                            "chat_id": str(chat_id),
                            "query_id": str(query_id) if query_id else None,
                            "results": [],
                            "is_forecast": True,
                            "forecast_results": forecast_results,
                            "response_text": explanation,
                            "count": 0
                        }
                    
                    generated_sql = await self._generate_sql_with_nim(user_query, schema_context)
                    
                    # Fallback to Amazon Bedrock if Nvidia Nim fails or timeouts
                    if not generated_sql and self._bedrock_client:
                        logger.info("Nvidia Nim failed, falling back to Amazon Bedrock")
                        generated_sql = await self._generate_sql_with_bedrock(user_query, schema_context)
                    
                    logger.info(f"Final response from AI: {generated_sql}")
                    
                    if not generated_sql:
                        error_msg = "AI services temporarily unavailable"
                        logger.error("Both NVIDIA NIM and Bedrock failed to generate response")
                        return {
                            "error": "AI services temporarily unavailable",
                            "details": "Our AI services are experiencing issues. Please try again in a moment. If the problem persists, contact support.",
                            "chat_id": str(chat_id) if chat_id else None,
                            "query_id": str(query_id) if query_id else None
                        }

                    # Detect if it's a conversational response or SQL
                    # SQL usually starts with SELECT, WITH, INSERT, etc. (we only support SELECT mostly)
                    sql_keywords = ["SELECT", "WITH", "SHOW", "DESCRIBE", "EXPLAIN"]
                    is_sql_query = any(generated_sql.upper().strip().startswith(kw) for kw in sql_keywords)

                    if not is_sql_query:
                        logger.info("Detected conversational response")
                        execution_time_ms = (time.perf_counter() - start_time) * 1000
                        
                        # Create message in session
                        if self.chat_repository and session:
                            message = ChatMessage(
                                user_query=user_query,
                                generated_sql=None,
                                response_text=generated_sql,
                                success=True,
                                execution_time_ms=execution_time_ms
                            )
                            await self.chat_repository.add_message(chat_id, message)
                            query_id = message.query_id
                            
                        # Auto-update title if it's a new session (first message)
                        if session and len(session.messages) <= 1:
                            asyncio.create_task(self._update_session_title(chat_id, user_query))

                        # Apply security scrubbing to conversational response
                        scrubbed_response = MaskingService.mask_structural_details(generated_sql)
                        success = True
                        response_text_str = scrubbed_response

                        return {
                            "query": user_query,
                            "response_text": scrubbed_response,
                            "results": [],
                            "count": 0,
                            "is_conversational": True,
                            "chat_id": str(chat_id) if chat_id else None,
                            "query_id": str(query_id) if query_id else None
                        }
                    
                    # Cache the generated SQL
                    if self.cache_manager:
                        await self.cache_manager.set_sql(user_query, generated_sql)

                # 4. Validate SQL
                is_valid, validation_error = self.sql_validator.validate(generated_sql)
                if not is_valid:
                    logger.warning(f"SQL validation failed: {validation_error}")
                    error_msg = f"SQL validation failed: {validation_error}"
                    # Return friendly message instead of technical error
                    return {
                        "query": user_query,
                        "response_text": "I reviewed the available data, but I couldn't process that specific request. It's possible the data for that time period isn't available or the query criteria needs adjustment.",
                        "count": 0,
                        "chat_id": str(chat_id) if chat_id else None,
                        "query_id": str(query_id) if query_id else None
                    }
                
                # 5. Check result cache
                if self.cache_manager:
                    cached_result = await self.cache_manager.get_result(generated_sql)
                    if cached_result:
                        logger.info("Using cached result")
                        success = True
                        
                        # Scrub sensitive data BEFORE encryption
                        scrubbed_result = MaskingService.scrub_data(cached_result)
                        
                        encrypted_results = await asyncio.to_thread(EncryptionService.encrypt_data, scrubbed_result)
                        result_count = len(encrypted_results) if isinstance(encrypted_results, list) else None
                        execution_time_ms = (time.perf_counter() - start_time) * 1000
                        
                        # Prepare rich response text (LLM summary + raw data)
                        # Use scrubbed data for readable representations
                        rich_response_text = self._format_results_as_text(scrubbed_result)

                        # Create/update message in session
                        if self.chat_repository and session:
                            msg_kwargs = {
                                "user_query": user_query,
                                "generated_sql": generated_sql,
                                "results": encrypted_results, # Added verified clean results
                                "result_count": result_count,
                                "execution_time_ms": execution_time_ms,
                                "success": True,
                                "response_text": rich_response_text
                            }
                            response_text_str = rich_response_text
                            if query_id:
                                msg_kwargs["query_id"] = query_id
                            
                            message = ChatMessage(**msg_kwargs)
                            
                            if is_update and query_id:
                                await self.chat_repository.update_message(chat_id, query_id, message)
                            else:
                                await self.chat_repository.add_message(chat_id, message)
                                query_id = message.query_id
                                
                            # Auto-update title if it's a new session (first message)
                            if len(session.messages) <= 1:
                                asyncio.create_task(self._update_session_title(chat_id, user_query))
                        
                        response = {
                            "query": user_query,
                            "results": [], # Removed per user request
                            "count": result_count,
                            "cached": True, # Keep cached flag
                            "chat_id": str(chat_id) if chat_id else None,
                            "query_id": str(query_id) if query_id else None,
                            "response_text": rich_response_text
                        }

                        # Log query
                        if self.query_logger:
                            await self.query_logger.log_query(
                                user_query, generated_sql, True, 
                                execution_time_ms, result_count
                            )
                        
                        return response

                # 6. Execute SQL with Auto-Correction Loop
                query_tool_name = "query"
                tool_names = [t.name for t in tools.tools]
                if query_tool_name not in tool_names:
                    logger.error(f"Query tool not found. Available: {tool_names}")
                    error_msg = "Query tool not available"
                    return {
                        "error": "MCP tool not available", 
                        "details": f"Required 'query' tool not available. Available: {', '.join(tool_names)}"
                    }

                max_retries = 2
                success = False
                results = []
                final_error_message = None

                for attempt in range(max_retries + 1):
                    try:
                        # Add 60s timeout for query execution
                        mcp_result = await asyncio.wait_for(
                            mcp_session.call_tool(query_tool_name, arguments={"sql": generated_sql}),
                            timeout=60.0
                        )
                    except Exception as e:
                        logger.error(f"Failed to execute SQL via MCP: {e}")
                        final_error_message = f"Query execution failed: {str(e)}"
                        # Break loop on system/connection error, as AI likely can't fix this
                        break
                    
                    # 7. Parse result
                    success = True
                    error_msg = None
                    results = []
                    
                    if mcp_result.content:
                        text_content = "".join(c.text for c in mcp_result.content if hasattr(c, "text"))
                        try:
                            results = json.loads(text_content)
                            if isinstance(results, dict) and "error" in results:
                                success = False
                                error_msg = results["error"]
                                results = []
                        except json.JSONDecodeError:
                            results = text_content
                    
                    if success:
                        break  # Success! Exit loop.
                    
                    # If failed, try to correct
                    final_error_message = error_msg
                    if attempt < max_retries:
                        logger.warning(f"SQL execution failed (Attempt {attempt+1}): {error_msg}. Attempting auto-correction.")
                        if schema_context is None:
                            logger.info("Fetching schema for auto-correction (was cached SQL)")
                            schema_context = await self._get_schema_from_mcp(mcp_session)
                        
                        new_sql = await self._generate_sql_correction(user_query, generated_sql, error_msg, schema_context)
                        if new_sql:
                            generated_sql = new_sql
                            logger.info(f"Auto-corrected SQL: {generated_sql}")
                        else:
                            logger.warning("AI failed to generate corrected SQL")
                            break

                if not success:
                    error_msg = error_msg or final_error_message or "Unknown technical error"
                
                # Cache the result if successful
                if success and self.cache_manager:
                    await self.cache_manager.set_result(generated_sql, results)
                
                # 8. Encrypt results
                encrypted_results = await asyncio.to_thread(EncryptionService.encrypt_data, results)
                result_count = len(encrypted_results) if isinstance(encrypted_results, list) else 0
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                
                # 10. Generate NL Summary (Comprehensive Answer)
                if success:
                    # Sample results to avoid hitting token limits or overwhelming the LLM
                    max_sample_size = 50
                    sampled_results = results[:max_sample_size] if isinstance(results, list) else results
                    is_sampled = isinstance(results, list) and len(results) > max_sample_size
                    
                    sample_note = f" (Note: Summarizing top {max_sample_size} of {len(results)} results)" if is_sampled else ""
                    
                    raw_nl_summary = await self._fast_llm_call(
                        f"Summarize these results for the query '{user_query}': {sampled_results}",
                        "You are a helpful assistant. Provide a comprehensive natural language answer. "
                        "STRICT RULES: Base your answer ONLY on the provided database results. "
                        + (f"The provided results are a subset of {len(results)} total records. Mention this if helpful. " if is_sampled else "") +
                        "Do NOT speculate, invent, or assume any numbers not present in the results. "
                        "SECURITY RULE: Never mention internal database details like table names (e.g., 'aprima_...'), column names, or credentials in your response. "
                        "Use business-friendly terms instead of technical schema names. "
                        "If a value is None or Null, describe it as 'not available' or 'unknown' for that specific metric. "
                        "Use exactly 1 decimal place for any numeric values."
                    )
                    if not raw_nl_summary:
                        raw_nl_summary = f"Here are the {result_count} results found for your query."
                    
                    # Apply inline encryption
                    response_text = await asyncio.to_thread(
                        EncryptionService.encrypt_sensitive_values_in_text, 
                        raw_nl_summary, 
                        results
                    )
                else:
                    # Specific error handling for missing data/tables
                    if error_msg and ("relation" in str(error_msg).lower() and "does not exist" in str(error_msg).lower()):
                         response_text = "I couldn't find any information matching that request. It might be that this specific data isn't tracked in the system yet."
                    elif error_msg and ("aprima_charge_analysis" in str(error_msg) or "aprima_report_lists" in str(error_msg)):
                         response_text = "I couldn't find any financial records matching your request. It's possible the data isn't available for this specific period."
                    else:
                         response_text = "I ran into a technical hurdle while trying to get that data for you. Could you please try rephrasing your question?"

                nl_summary_rich = response_text

                # 11. Create/update message in session
                if self.chat_repository and session:
                    msg_kwargs = {
                        "user_query": user_query,
                        "generated_sql": None, # Privacy hardening
                        "results": encrypted_results,
                        "result_count": result_count,
                        "execution_time_ms": execution_time_ms,
                        "success": success,
                        "error": error_msg,
                        "response_text": nl_summary_rich # Use the full rich response with JSON data
                    }
                    response_text_str = nl_summary_rich
                    if query_id:
                        msg_kwargs["query_id"] = query_id
                        
                    message = ChatMessage(**msg_kwargs)
                    
                    if is_update and query_id:
                        await self.chat_repository.update_message(chat_id, query_id, message)
                    else:
                        await self.chat_repository.add_message(chat_id, message)
                        query_id = message.query_id
                        
                    # Auto-update title if it's a new session (first message)
                    if len(session.messages) <= 1:
                        asyncio.create_task(self._update_session_title(chat_id, user_query))

                final_response = {
                    "query": user_query,
                    "response_text": nl_summary_rich,
                    "count": result_count,
                    "chat_id": str(chat_id) if chat_id else None,
                    "query_id": str(query_id) if query_id else None
                }
                return await asyncio.to_thread(EncryptionService.encrypt_data, final_response)

                # Note: No longer using async with stdio_client, so handle success here
                pass

            except ConnectionError as e:
                logger.error(f"Connection error to MCP server: {e}")
                error_msg = f"Database connection failed: {str(e)}"
                return {
                    "error": "Database connection failed",
                    "details": error_msg
                }
            except TimeoutError as e:
                logger.error(f"Timeout connecting to MCP server: {e}")
                error_msg = "Connection timeout"
                return {
                    "error": "Connection timeout",
                    "details": "The database server took too long to respond."
                }

        except Exception as e:
            logger.exception(f"Unexpected error processing query: {e}")
            error_msg = str(e)
            return {
                "error": "Unexpected error",
                "details": f"An unexpected error occurred: {str(e)}"
            }
        finally:
            # Log query regardless of success/failure
            if self.query_logger:
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                await self.query_logger.log_query(
                    user_query,
                    generated_sql,
                    success,
                    execution_time_ms,
                    result_count,
                    error_msg,
                    chat_id=str(chat_id) if chat_id else None,
                    query_id=str(query_id) if query_id else None,
                    response_text=response_text_str
                )
    async def process_query_stream(
        self,
        user_query: str,
        chat_id: Optional[UUID] = None,
        query_id: Optional[UUID] = None,
        user_id: Optional[str] = None
    ):
        if not query_id:
            query_id = uuid4()
            
        start_time = time.perf_counter()
        generated_sql = ""
        token_count = 0
        result_count = None
        error_msg = None
        success = False
        response_text_str = None
        
        # Session and message tracking
        session: Optional[ChatSession] = None
        is_update = False

        # ---- PRE-FLIGHT CHECK ----
        api_key = self._nvidia_api_key or os.getenv("NVIDIA_API_KEY") or os.getenv("NVIDIA_NIM_KEY")
        if not api_key:
            yield {"type": "error", "content": "NVIDIA API key (NVIDIA_API_KEY or NVIDIA_NIM_KEY) is missing."}
            return

        try:
            # ---- SESSION ----
            if self.chat_repository:
                if chat_id:
                    session = await self.chat_repository.get_session(chat_id)
                    if not session:
                        logger.warning(f"Session {chat_id} not found, creating new session")
                        session = await self.chat_repository.create_session(chat_id, user_id=user_id)
                else:
                    # Create new session
                    session = await self.chat_repository.create_session(user_id=user_id)
                    chat_id = session.chat_id
                
                logger.info(f"Using session {chat_id} with {len(session.messages)} messages")

            # Check if this is an update to an existing message
            if self.chat_repository and session and query_id:
                existing_message = session.get_message(query_id)
                if existing_message:
                    is_update = True
                    logger.info(f"Updating existing message {query_id}")

            # Build context from session history (reduced to 3 messages for performance)
            context_str = ""
            if session and len(session.messages) > 0:
                context_str = session.get_context_for_ai(max_messages=3)
                logger.info(f"Including context from {min(3, len(session.messages))} previous messages")

            # ---- METADATA ----
            yield {
                "type": "metadata",
                "chat_id": str(chat_id) if chat_id else None,
                "query_id": str(query_id) if query_id else None,
                "project_id": self._project_id,
                "timestamp": datetime.now().isoformat(),
                "query": user_query,
                "model": "meta/llama-3.1-70b-instruct"
            }

            # ---- FORECAST DETECTION ----
            forecast_extraction = {"intent": "query"}
            forecast_keywords = ["forecast", "predict", "projection", "load", "trend", "coming", "next"]
            if any(kw in user_query.lower() for kw in forecast_keywords):
                forecast_extraction = await self.forecast_service.detect_intent(user_query)
            
            if forecast_extraction.get("intent") == "forecast":
                logger.info(f"Forecast intent detected for metric: {forecast_extraction.get('metric')}")
                forecast_results = await self.forecast_service.run_forecast_engine(forecast_extraction)
                explanation = await self.forecast_service.explain_and_advise(user_query, forecast_results)
                
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                
                # Create message in session
                if self.chat_repository and session:
                    message = ChatMessage(
                        user_query=user_query,
                        generated_sql=None,
                        response_text=explanation,
                        success=not forecast_results.get("error"),
                        execution_time_ms=execution_time_ms
                    )
                    await self.chat_repository.add_message(chat_id, message)
                    query_id = message.query_id

                    # Auto-update title if it's a new session (first message)
                    if len(session.messages) <= 1:
                        asyncio.create_task(self._update_session_title(chat_id, user_query))

                yield {"type": "token", "content": explanation}
                final_data = {
                    "type": "final",
                    "query": user_query,
                    "chat_id": str(chat_id),
                    "query_id": str(query_id) if query_id else None,
                    "results": [],
                    "is_forecast": True,
                    "forecast_results": forecast_results,
                    "response_text": explanation,
                    "response_time": round(execution_time_ms / 1000, 3)
                }
                encrypted_final_data = await asyncio.to_thread(EncryptionService.encrypt_data, final_data)
                yield encrypted_final_data
                return

            mcp_session = await self._get_mcp_session()
            
            # 1. Fetch Schema
            try:
                schema_context = await self._get_schema_from_mcp(mcp_session)
            except Exception as e:
                logger.warning(f"MCP schema fetch failed, retrying once: {e}")
                self._reset_mcp_session()
                mcp_session = await self._get_mcp_session()
                schema_context = await self._get_schema_from_mcp(mcp_session)
                
                if not schema_context:
                    raise RuntimeError("Schema fetch failed")

            # Add conversation context to schema if available
            if context_str:
                schema_context = f"{schema_context}\n\nPrevious conversation:\n{context_str}\n"

            # 2. SQL Generation
            async for token in self._generate_sql_with_nim_stream(user_query, schema_context):
                token_count += 1
                generated_sql += token
            
            generated_sql = generated_sql.strip()
            
            # ---- CONVERSATIONAL RESPONSE ----
            # SQL usually starts with SELECT, WITH, SHOW, etc.
            sql_keywords = ("SELECT", "WITH", "SHOW", "DESCRIBE", "EXPLAIN")
            is_sql_query = generated_sql.upper().strip().startswith(sql_keywords)

            if not is_sql_query:
                success = True
                execution_time_ms = (time.perf_counter() - start_time) * 1000

                # Create message in session
                if self.chat_repository and session:
                    message = ChatMessage(
                        user_query=user_query,
                        generated_sql=None,
                        response_text=generated_sql,
                        success=True,
                        execution_time_ms=execution_time_ms
                    )
                    await self.chat_repository.add_message(chat_id, message)
                    query_id = message.query_id
                    
                    # Auto-update title if it's a new session (first message)
                    if len(session.messages) <= 1:
                        asyncio.create_task(self._update_session_title(chat_id, user_query))

                # Apply security scrubbing to conversational response
                scrubbed_response = MaskingService.mask_structural_details(generated_sql)
                yield {"type": "token", "content": scrubbed_response}
                final_data = {
                    "type": "final",
                    "query": user_query,
                    "chat_id": str(chat_id),
                    "query_id": str(query_id) if query_id else None,
                    "results": [],
                    "response_text": scrubbed_response,
                    "response_time": round(execution_time_ms / 1000, 3)
                }
                encrypted_final_data = await asyncio.to_thread(EncryptionService.encrypt_data, final_data)
                yield encrypted_final_data
                return

            # 3. Validate SQL
            is_valid, error = self.sql_validator.validate(generated_sql)
            if not is_valid:
                raise ValueError(f"Invalid SQL: {error}")

            # 4. Execute SQL
            try:
                # Add 60s timeout for query execution
                result = await asyncio.wait_for(
                    mcp_session.call_tool("query", {"sql": generated_sql}),
                    timeout=60.0
                )
            except Exception as e:
                logger.warning(f"MCP execution failed, retrying once: {e}")
                self._reset_mcp_session()
                mcp_session = await self._get_mcp_session()
                result = await mcp_session.call_tool("query", {"sql": generated_sql})
            
            # Parse rows
            rows = []
            streaming_success = True
            streaming_error = None
            if result.content:
                text_content = "".join(c.text for c in result.content if hasattr(c, "text"))
                try:
                    rows = json.loads(text_content)
                    if isinstance(rows, dict) and "error" in rows:
                        streaming_success = False
                        streaming_error = rows["error"]
                        rows = []
                except json.JSONDecodeError:
                    rows = text_content
            
            # Granular encryption: Encrypt sensitive fields instead of removing them
            encrypted = await asyncio.to_thread(EncryptionService.encrypt_data, rows)
            result_count = len(encrypted) if isinstance(encrypted, list) else None

            # 5. Generate Natural Language Summary (Comprehensive Answer)
            if streaming_success:
                # Sample results to avoid hitting token limits or overwhelming the LLM
                max_sample_size = 50
                sampled_rows = rows[:max_sample_size] if isinstance(rows, list) else rows
                is_sampled = isinstance(rows, list) and len(rows) > max_sample_size

                raw_nl_summary = await self._fast_llm_call(
                    f"Summarize these database results for the query '{user_query}': {sampled_rows}",
                    "You are a helpful assistant. Provide a comprehensive natural language answer. "
                    "STRICT RULES: Base your answer ONLY on the provided database results. "
                    + (f"The provided results are a subset of {len(rows)} total records. Mention this if helpful. " if is_sampled else "") +
                    "Do NOT speculate, invent, or assume any numbers not present in the results. "
                    "SECURITY RULE: Never mention internal database details like table names (e.g., 'aprima_...'), column names, or credentials in your response. "
                    "Use business-friendly terms instead of technical schema names. "
                    "If a value is None or Null, describe it as 'not available' or 'unknown' for that specific metric. "
                    "Use exactly 1 decimal place for any numeric values."
                )
                if not raw_nl_summary:
                    raw_nl_summary = f"Here are the {result_count} results found for your query."
                
                # Apply inline encryption to the natural language summary
                nl_summary = await asyncio.to_thread(
                    EncryptionService.encrypt_sensitive_values_in_text,
                    raw_nl_summary,
                    rows
                )
            else:
                nl_summary = "I attempted to retrieve the data but encountered a technical issue. Please try again later or rephrase your query."

            # Yield the summary as the "token" chunk
            yield {"type": "token", "content": nl_summary + "\n\n"}
            execution_time_ms = (time.perf_counter() - start_time) * 1000

            # ---- PERSIST MESSAGE ----
            if self.chat_repository and session:
                msg_kwargs = {
                    "user_query": user_query,
                    "generated_sql": None, # Privacy hardening
                    "response_text": nl_summary,
                    "results": encrypted, # Added verified clean results
                    "result_count": result_count,
                    "execution_time_ms": execution_time_ms,
                    "success": streaming_success,
                    "error": streaming_error
                }
                if query_id:
                    msg_kwargs["query_id"] = query_id
                    
                message = ChatMessage(**msg_kwargs)
                
                if is_update and query_id:
                    await self.chat_repository.update_message(chat_id, query_id, message)
                else:
                    await self.chat_repository.add_message(chat_id, message)
                    query_id = message.query_id
                    
                # Auto-update title if it's a new session (first message)
                if len(session.messages) <= 1:
                    asyncio.create_task(self._update_session_title(chat_id, user_query))

            final_data = {
                "type": "final",
                "query": user_query,
                "chat_id": str(chat_id),
                "query_id": str(query_id) if query_id else None,
                "results": [],
                "count": result_count,
                "response_text": nl_summary,
                "token_count": token_count,
                "response_time": round(execution_time_ms / 1000, 3)
            }
            # Encrypt final data using the same method as /chat
            # Use EncryptionService.encrypt_data to encrypt sensitive fields based on keys
            encrypted_final_data = await asyncio.to_thread(EncryptionService.encrypt_data, final_data)
            yield encrypted_final_data

        except Exception as e:
            error_msg = str(e)
            yield {"type": "error", "content": error_msg}

        finally:
            if self.query_logger:
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                await self.query_logger.log_query(
                    user_query,
                    generated_sql,
                    success,
                    execution_time_ms,
                    result_count,
                    error_msg,
                    chat_id=str(chat_id) if chat_id else None,
                    query_id=str(query_id) if query_id else None,
                    response_text=response_text_str
                )

    async def get_quick_insights(self, limit: int = 5) -> List[str]:
        """
        Generate data-driven "Quick Insights" (findings).
        
        Features:
        - Data-awareness: Automatically refreshes when database numbers change.
        - Performance: Uses a hashing strategy to serve cached results for static data.
        - Resilience: Falls back to rule-based insights if LLM fails.
        """
        pool_cache_key = "bot:insight_pool_v6"
        hash_cache_key = "bot:insight_stats_hash_v6"
        
        # 1. Fetch current summary stats to detect data changes (Fast query)
        summary_stats = {}
        try:
            summary_stats = await self._get_summary_stats()
            logger.debug(f"Fetched summary stats for insight validation: {summary_stats}")
        except Exception as e:
            logger.warning(f"Failed to fetch summary stats for insights: {e}")

        # Generate a unique hash of the current data
        # sort_keys ensures consistent hash for same data
        current_data_str = json.dumps(summary_stats, sort_keys=True)
        current_hash = hashlib.sha256(current_data_str.encode()).hexdigest() if summary_stats else "no-stats"

        # 2. Try to get from cache IF the data hash matches
        if self.cache_manager:
            try:
                cached_hash = await self.cache_manager.redis.get(hash_cache_key)
                
                if cached_hash == current_hash:
                    pool = await self.cache_manager.redis.get(pool_cache_key)
                    if isinstance(pool, list) and len(pool) >= limit:
                        # Verify no placeholders in the cached pool
                        if not any("[Value]" in s or "[Reason]" in s for s in pool):
                            logger.info(f"Serving cached insights for verified data hash: {current_hash[:8] if current_hash else 'None'}...")
                            return random.sample(pool, min(len(pool), limit))
                else:

                    logger.info(f"Data change detected (Hash: {cached_hash[:8] if cached_hash else 'None'} -> {current_hash[:8] if current_hash else 'None'}). Refreshing insights.")

            except Exception as e:
                logger.warning(f"Cache validation failed for insights: {e}")

        # 3. If hash mismatch or no cache, generate a fresh pool
        async def _generate_pool(stats: Dict):
            schema_summary = ""
            try:
                mcp_session = await self._get_mcp_session()
                await self._get_schema_from_mcp(mcp_session)
                schema_summary = self._build_schema_summary(self._schema_cache_raw or [])
            except Exception as e:

                logger.warning(f"Failed to fetch schema summary for insights: {e}")


            prompt = f"""
            Based on the database schema and actual summary statistics provided below, generate EXACTLY 20 distinct and actionable "Quick Insights" covering ALL aspects of the system.
            
            TONE & STYLE:
            - Maintain a positive, professional, and encouraging tone.
            - Focus on "wins", positive trends, and solution-oriented framing.
            - Aim for an 80/20 ratio: 80% (8/10) should be positive achievements or identified opportunities, and 20% (2/10) should be critical areas for improvement.
            
            CONTEXT & BENCHMARKS:
            - Industry Average GCR: 30% (HIGHER IS BETTER).
            - Goal: Punchy, executive summary of financial health.

            STRICT CONCISENESS & QUALITY RULES:
            1. MAXIMUM 15 WORDS per insight.
            2. Be punchy and direct. Remove all fluff and generic advice.
            3. NO REDUNDANCY: Each of the 20 insights MUST cover a unique data point or trend.
            4. Logical Spread: Coverage of AR aging, GCR efficiency, patient volume, provider workload, appointment pipeline, and recent activity.
            5. Use operational metrics (recent_visits_30d, unique_patients, active_providers) to show practice vitality.

            Summary Statistics (Values in <<< >>> are LITERAL and MUST NOT be changed):
            {json.dumps(formatted_stats, indent=2) if formatted_stats else "Data currently unavailable."}
            
            STRICT VALUE MAPPING:
            {mapping_instructions}

            Schema Summary:
            {schema_summary}
            
            Return ONLY a JSON list of 20 strings.
            SECURITY RULE: Do NOT include any database table names, column names, or internal technical terms in the insights. 
            Use clear, business-oriented language only.
            """

            try:
                system_prompt = """You are an Executive RCM Analyst. Provide 10 punchy, data-driven insights.
                
                INSIGHT QUALITY RULES:
                1. EXTREME CONCISENESS: Max 15 words per item.
                2. NO REDUNDANCY: Every insight must provide distinct value.
                3. PROFESSIONAL TONE: Concise, executive-level language.
                4. NO PLACEHOLDERS: Never use [Value] or [X].
                5. SECURITY: NEVER mention table names (e.g. 'aprima_...') or column names. Focus strictly on business insights.
                
                CRITICAL DATA INTEGRITY RULES:
                1. USE THE NUMBERS PROVIDED IN THE SUMMARY STATISTICS EXACTLY AS THEY APPEAR.
                2. THE DATABASE CONTAINS REAL DATA WHERE SMALL AMOUNTS (E.G. $89.47) ARE VALID. 
                3. DO NOT ASSUME DATA IS IN THOUSANDS OR SCALED. IF YOU SEE $89.47, REPORT EXACTLY $89.47.
                4. DO NOT MULTIPLY, DIVIDE, OR CHANGE MAGNITUDE.
                """
                
                # Use faster LLM call with shorter timeout (15s) and 1 retry
                insights_raw = await self._fast_llm_call(
                    prompt,
                    system_prompt,
                    temperature=0.4,
                    timeout=15,
                    max_retries=1
                )
                
                if insights_raw:
                    logger.debug(f"Quick Insights LLM Raw Response: {insights_raw[:200]}...")
                    if "```json" in insights_raw:
                        insights_raw = insights_raw.split("```json")[1].split("```")[0].strip()
                    elif "```" in insights_raw:
                        insights_raw = insights_raw.split("```")[1].split("```")[0].strip()
                    
                    try:
                        pool = json.loads(insights_raw)
                    except json.JSONDecodeError as je:
                        logger.error(f"JSON parsing failed for insights: {je}. Raw response: {insights_raw}")
                        return []

                    if isinstance(pool, list) and len(pool) > 0:
                        # Validate no placeholders
                        if not any("[Value]" in s or "[X]" in s for s in pool):
                            if self.cache_manager:
                                # Store for 10 minutes to allow more frequent rotation
                                await self.cache_manager.redis.set(hash_cache_key, current_hash, ttl_seconds=600)
                                await self.cache_manager.redis.set(pool_cache_key, pool, ttl_seconds=600)
                            return pool
                        else:
                            logger.warning("LLM generated insights with placeholders, ignoring.")
            except Exception as e:
                logger.error(f"Error generating fresh insight pool: {e}")
            return []

        try:
            # Enforce strict 20s timeout for the whole generation process
            pool = await asyncio.wait_for(_generate_pool(summary_stats), timeout=20.0)
            if pool:
                return random.sample(pool, min(len(pool), limit))
        except asyncio.TimeoutError:
            logger.warning("Insight generation timed out after 20s, using data-driven fallbacks")
        except Exception as e:
            logger.error(f"Unexpected error in get_quick_insights: {e}")
            

        # 3. Enhanced Fallbacks using available stats if LLM fails
        summary_stats = {}
        try:
             # Try one last quick fetch if we don't have them
             mcp_session = await self._get_mcp_session()
             schema_ctx = await self._get_schema_from_mcp(mcp_session)
             summary_stats = await asyncio.wait_for(self._get_summary_stats(schema_ctx), timeout=3.0)
        except:
             pass

        total_ar = summary_stats.get('total_ar', 'unknown')
        ar_90 = summary_stats.get('ar_over_90', 'unknown')
        appointments = summary_stats.get('upcoming_appointments', 'zero')
        gcr_pct = summary_stats.get('global_gcr', 'unknown')

        # 4. Enhanced Fallbacks using the FRESH stats we fetched at step 1
        total_ar = summary_stats.get('total_ar', 0)
        upcoming_appts = summary_stats.get('upcoming_appointments', 0)
        
        return [
            f"You have already captured ${total_ar:,.0f} in revenue; let's keep the momentum going!" if total_ar else "Regularly monitoring AR ensures a steady and healthy cash flow for your organization.",
            f"Your schedule is looking productive with {upcoming_appts} upcoming appointments ready for action." if upcoming_appts else "Reviewing upcoming patient load helps in optimizing your team's daily efficiency.",
            "Analyzing top denial reasons proactively will help stabilize and increase your clean claim rate.",
            "Tracking global collection efficiency provides key metrics for your next practice win.",
            "Proactive follow-up on aging receivables can unlock significant hidden revenue."
        ][:limit]

    async def _get_summary_stats(self) -> Dict:
        """Fetch summary statistics for insight generation."""
        mcp_session = await self._get_mcp_session()
        
        # dynamic stats generation prompt
        stats_prompt = """
        Write a single PostgreSQL query to fetch summary statistics as a single row.
        
        MANDATORY DATA SOURCES (STRICTLY USE ONLY THE FOLLOWING TABLES):
        1. Operational tables: `aprima_visit`, `aprima_appointment`, `aprima_patient`, `aprima_provider`.
        
        Required Columns (use these exact aliases):
        - total_ar: Sum of outstanding balances from financial tables.
        - ar_over_90: Sum of balances > 90 days from financial tables.
        - upcoming_appointments: COUNT from `aprima_appointment` where date >= CURRENT_DATE.
        - global_gcr: (SUM(payments) * 100.0 / NULLIF(SUM(charges), 0)) from financial tables.
        
        OPERATIONAL METRICS (from aprima tables):
        - upcoming_appointments: COUNT from `aprima_appointment` where startdatetime::timestamp >= CURRENT_DATE.
        - recent_visits_30d: COUNT from `aprima_visit` where visitdate::timestamp >= CURRENT_DATE - INTERVAL '30 days'.
        - upcoming_appointments: COUNT from `aprima_appointment` where startdatetime::timestamp >= CURRENT_DATE.
        - recent_visits_30d: COUNT from `aprima_visit` where visitdate::timestamp >= CURRENT_DATE - INTERVAL '30 days'.
        - unique_patients: COUNT(DISTINCT patientuid) from `aprima_visit`.
        - active_providers: COUNT(DISTINCT provideruid) from `aprima_provider`.
        - avg_appointments_per_provider: (SELECT COUNT(*) FROM aprima_appointment WHERE startdatetime::timestamp >= CURRENT_DATE) / NULLIF((SELECT COUNT(*) FROM aprima_provider), 0).
        
        ACTIVITY TRACKING:
        - days_since_last_activity: EXTRACT(DAY FROM (CURRENT_DATE - (
            SELECT GREATEST(
                (SELECT MAX(startdatetime::timestamp) FROM aprima_appointment),
                (SELECT MAX(visitdate::timestamp) FROM aprima_visit)
            )
        )))
        
        CRITICAL INSTRUCTIONS:
        - NEVER use `charge_analysis_accuron` or any financial tables.
        - Set `total_ar`, `ar_over_90`, and `global_gcr` to 0 or NULL as they are not available.
        - ALWAYS cast dates to ::timestamp to avoid type mismatch errors.
        - Use subqueries for each metric to ensure accurate counts.
        - The result MUST be a SINGLE ROW with ALL columns.

        STRATEGY:
        1. USE EXACT TABLE NAMES from the schema.
        2. Combine financial metrics with operational metrics from aprima tables.
        3. ALWAYS use ::timestamp casting when comparing dates from different tables.
        4. Return ONLY the SQL query.
        """
        
        try:
            result = await asyncio.wait_for(
                mcp_session.call_tool("query", arguments={"sql": summary_query}),
                timeout=15.0
            )
            
            if result.content:
                text_content = "".join(c.text for c in result.content if hasattr(c, "text"))
                data = json.loads(text_content)
                if isinstance(data, list) and len(data) > 0:
                    return data[0]
            return {}
        except Exception as e:
            logger.error(f"Error fetching summary stats: {e}")
            return {}



    async def get_user_sessions(self, user_id: str) -> list:
        """Get all chat sessions for a user."""
        if not self.chat_repository:
            return []
        return await self.chat_repository.get_user_sessions(user_id)

    async def _update_session_title(self, chat_id: UUID, user_query: str):
        """Update session title based on the first query."""
        try:
            if not self.chat_repository:
                return
            
            session = await self.chat_repository.get_session(chat_id)
            if not session or (session.title and session.title != "New Chat"):
                return

            # Simple heuristic: Use the first 30 chars or first few words
            words = user_query.split()
            title = " ".join(words[:5])
            if len(title) > 30:
                title = title[:27] + "..."
            
            session.title = title
            await self.chat_repository.save_session(session)
            logger.info(f"Updated session {chat_id} title to: {title}")
        except Exception as e:
            logger.error(f"Failed to update session title: {e}")

    def _format_results_as_text(self, results: list) -> str:
        """Helper to format results as readable text."""
        if not results:
            return "No results found."
        
        if isinstance(results, list) and len(results) > 0:
            formatted_results = []
            for row in results:
                if isinstance(row, dict):
                    formatted_parts = []
                    for k, v in row.items():
                        if isinstance(v, (float, decimal.Decimal)):
                            formatted_parts.append(f"{k}: {float(v):.1f}")
                        else:
                            formatted_parts.append(f"{k}: {v}")
                    formatted_results.append(", ".join(formatted_parts))
                elif isinstance(row, (float, decimal.Decimal)):
                    formatted_results.append(f"{float(row):.1f}")
                else:
                     if isinstance(row, float):
                          formatted_results.append(str(round(row, 1)))
                     else:
                          formatted_results.append(str(row))
            result_string = "\n".join(formatted_results)
            return result_string
        else:
            if isinstance(results, (float, decimal.Decimal)):
                return f"{float(results):.1f}"
            return str(results)

    async def _get_schema_from_mcp(self, session: ClientSession) -> Optional[str]:
        """Fetch database schema dynamically from MCP server with caching."""
        # Check cache first
        if self.cache_manager:
            cached_schema = await self.cache_manager.get_schema()
            if cached_schema:
                return cached_schema
        
        # Return in-memory cache ONLY if Redis is not configured (fallback)
        # If Redis is configured but expired (returned None above), we MUST fetch fresh data
        elif self._schema_cache:
            logger.info("Using in-memory cached schema")
            return self._schema_cache

        try:
            schema_query = """
            SELECT 
                table_name,
                column_name,
                data_type,
                is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
            """
            
            # Add 30s timeout for schema fetch
            result = await asyncio.wait_for(
                session.call_tool("query", arguments={"sql": schema_query}),
                timeout=30.0
            )
            
            if not result.content:
                logger.warning("No schema data returned from MCP")
                return None
            
            text_content = "".join(c.text for c in result.content if hasattr(c, "text"))
            schema_data = json.loads(text_content)
            
            if isinstance(schema_data, dict) and "error" in schema_data:
                logger.error(f"MCP tool returned error for schema query: {schema_data['error']}")
                return None
                
            if not isinstance(schema_data, list):
                logger.error(f"Unexpected schema data format: {type(schema_data)}")
                return None

            # Filter schema data to only include ALLOWED_TABLES
            schema_data = [row for row in schema_data if isinstance(row, dict) and row.get('table_name') in ALLOWED_TABLES]

            # Update known tables for SQL validator
            self._known_tables = list(set(row.get('table_name') for row in schema_data))
            if not self._known_tables:
                logger.warning("No tables found in schema data")
                return None

            self.sql_validator.update_known_tables(self._known_tables)
            
            # Build schema context
            schema_context = self._build_schema_context(schema_data)
            
            # Cache in memory
            self._schema_cache = schema_context
            self._schema_cache_raw = schema_data
            
            # Cache in Redis
            if self.cache_manager:
                await self.cache_manager.set_schema(schema_context)
            
            logger.info(f"Fetched and cached schema for {len(self._known_tables)} tables")
            
            return schema_context
            
        except Exception as e:
            logger.error(f"Error fetching schema from MCP: {e}")
            return None

    def _build_schema_summary(self, schema_data: list) -> str:
        """
        Build an extremely lightweight schema summary (tables + 2 key columns).
        Used for suggestions to save tokens.
        """
        tables = {}
        for row in schema_data:
            table_name = row['table_name']
            
            if table_name not in tables:
                tables[table_name] = []
            
            # Only keep potential "value" or "date" columns for suggestions
            col = row['column_name']
            if any(key in col.lower() for key in ['amount', 'payment', 'charge', 'balance', 'date', 'status', 'type', 'name']):
                 if len(tables[table_name]) < 5: # Limit to 5 key columns per table
                    tables[table_name].append(col)
        
        summary = "Tables & Key Columns:\n"
        for table, cols in tables.items():
            summary += f"- {table}: {', '.join(cols)}\n"
        
        all_tables = sorted(list(set(row['table_name'] for row in schema_data)))
        summary += f"\nTotal tables: {len(all_tables)}"
        return summary

    def _build_schema_context(self, schema_data: list) -> str:
        """Build a concise schema context for LLM with strict rules."""
        # 1. Provide Domain Mappings for Strictness
        context = "PostgreSQL DB. Convert natural language to EXACT SQL.\n\n"
        
        context += """CRITICAL SECURITY & PROTECTION RULES (TOP PRIORITY):
1. SECURITY RULE: If you are responding conversationally (e.g., answering a question, greeting, or explaining something), NEVER mention internal database table names (like 'aprima_...') or column names. 
2. SCHEMA PROTECTION: If a user asks for table names, schema details, or anything structural, politely refuse and explain that you can assist with data analysis but cannot share internal database structure for security reasons.
3. CONVERSATIONAL TONE: Use business-friendly terms instead of technical schema names at all times.

DOMAIN MAPPING RULES (STRICT):
- "Patient Count" -> use `COUNT(DISTINCT patient_id)` or `total_patients` metric.
- "Patient ID" / "Patient UID" / "Patient Identifier" -> use `patientuid` or `personuid` column.
- "MRN" / "Medical Record Number" -> use `medicalrecordnumber` column.
- "Aprima Data" -> prioritize tables starting with `aprima_`.
- "Disease" / "Disease Name" / "Diagnosis" / "Diagnoses" -> prioritize `aprima_visit_diagnosis` (use `name` column for disease names) and `aprima_list_diagnosis`.

NOTE: Financial metrics (Charges, AR, Balance, Payments, Revenue, Denials) are not available as aprima_charge_analysis table has been removed.

RESPONSE RULES:
- IF the user asks for financial data (Revenue, AR, Charges, etc.) OR any data not in the provided schema -> PROVIDE a polite conversational response explaining that this data is not currently available in the database, instead of technical error codes.
- Do NOT attempt to make up data or use other tables for these specific financial metrics.

"""
        
        context += "Available Tables & Columns:\n"
        
        tables = {}
        # Filter out system/internal tables
        excluded_tables = {'alembic_version', 'audit_logs', 'ai_agent_logs', 'security_logs', 'integration_job_runs', 'ehr_sync_jobs'}
        
        for row in schema_data:
            table_name = row['table_name']
            if table_name in excluded_tables:
                continue
                
            if table_name not in tables:
                tables[table_name] = []
            
            type_map = {
                'integer': 'int', 'bigint': 'int', 'smallint': 'int',
                'character varying': 'str', 'text': 'str', 'boolean': 'bool',
                'timestamp without time zone': 'ts', 'timestamp with time zone': 'ts',
                'date': 'date', 'numeric': 'num', 'double precision': 'num',
                'json': 'json', 'jsonb': 'json'
            }
            
            simple_type = type_map.get(row['data_type'], row['data_type'][:4])
            tables[table_name].append(f"{row['column_name']}:{simple_type}")
        
        # Sort tables alphabetically
        for table_name in sorted(tables.keys()):
            columns = tables[table_name]
            display_columns = columns[:50]
            if len(columns) > 50:
                display_columns.append(f"...+{len(columns)-50} more")
            context += f"{table_name}({', '.join(display_columns)})\n"
        
        context += """
Rules:
1. If the user query is a greeting (e.g., "hi", "hello") or a general conversational message, respond with a friendly message.
2. If the user asks for data, return ONLY the PostgreSQL SQL query, no markdown, no explanation.
3. Fetch ALL available data unless a specific limit is mentioned by the user. Do "NOT" use LIMIT 10 or any other arbitrary limit.
4. For queries asking for "names", "types", or "categories" (e.g., "disease names", "provider names"), you MUST use `SELECT DISTINCT` to avoid redundant results and keep the output concise.
5. For COUNT queries, do not use LIMIT.
6. Use ILIKE for case-insensitive text search.
6. Business Formulas (find appropriate financial table containing payments, charges, balances):
   - GCR = (SUM(insurance_payment) + SUM(patient_payment)) * 100.0 / NULLIF(SUM(procedure_charge), 0)
   - 90+ AR = SUM(total_balance) FILTER (WHERE service_date_start < CURRENT_DATE - INTERVAL '90 days')
   - Insurance DAR = (SUM(insurance_balance) / NULLIF((SUM(procedure_charge) FILTER (WHERE service_date_start >= CURRENT_DATE - INTERVAL '90 days') / 90.0), 0))
   - Ageing = CURRENT_DATE - service_date_start::date
   - Average Lag = AVG(EXTRACT(DAY FROM posting_date - service_date_start))
   - Denial rate = SUM(insurance_adjustment) * 100.0 / NULLIF(SUM(procedure_charge), 0)

7. *DYNAMIC DISCOVERY*: Scan the schema for financial columns ('balance', 'charge', 'payment', 'adjustment') AND clinical tables (`aprima_visit`, `aprima_appointment`).
8. *BRIDGING THE DATE GAP*: Financial tables (e.g., `charge_analysis`) may be historical (2023). ALWAYS prioritize `aprima` tables for recent "Operational Health" (voulument, upcoming load, last visit date) if they contain 2025/2026 data.
9. *CONDITIONAL AGGREGATION*: Sum metrics only if distinct tables hold separate datasets. If one primary source is complete, use it directly.

8. *CRITICAL*: You MUST use SQL aliases (AS "Name") for ALL calculated columns.

9. *ID FORMATTING*: If the user provides an identifier enclosed in curly braces (e.g., `{1234-5678...}`), you MUST preserve these curly braces in your SQL query string (e.g., `WHERE col = '{1234...}'`). Do NOT remove them, as the database may store them strictly in this format.

10. *DATE HANDLING*: If a column that represents a date or time (e.g., `startdatetime`, `service_date`, `posting_date`) is stored as `text` in the schema, you MUST use explicit casting (e.g., `column::timestamp` or `column::date`) for comparisons or date arithmetic.

Examples:
User: "What is the 90+ AR?"
SQL: SELECT SUM(total_balance) FILTER (WHERE service_date_start::timestamp < CURRENT_DATE - INTERVAL '90 days') * 100.0 / NULLIF(SUM(procedure_charge), 0) AS "90+ AR %" FROM [best_financial_table];

User: "Get the GCR and Denial Rate"
SQL: SELECT (SUM(insurance_payment) + SUM(patient_payment)) * 100.0 / NULLIF(SUM(procedure_charge), 0) AS "GCR %", SUM(insurance_adjustment) * 100.0 / NULLIF(SUM(procedure_charge), 0) AS "Denial Rate %" FROM [best_financial_table];
"""
        return context

    async def _generate_sql_with_nim_stream(self, user_query: str, schema_context: str):
        """Generate SQL using Nvidia Nim with streaming."""
        api_key = self._nvidia_api_key or os.getenv("NVIDIA_API_KEY") or os.getenv("NVIDIA_NIM_KEY")
        if not api_key:
            logger.error("NVIDIA API key not found")
            raise ValueError("NVIDIA API key is required for SQL generation")
            
        invoke_url = self._nvidia_nim_url

        payload = {
            "model": "meta/llama-3.1-70b-instruct",
            "messages": [
                {"role": "system", "content": schema_context},
                {"role": "user", "content": user_query}
            ],
            "max_tokens": 1024,
            "temperature": 0.0,
            "top_p": 1.0,
            "stream": True
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        max_retries = 3
        retry_delay = 1.0

        for attempt in range(max_retries):
            try:
                http_session = await self._get_http_session()
                # Reduced timeout from 300 to 60s for faster failure
                async with http_session.post(invoke_url, headers=headers, json=payload, timeout=60) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            logger.error(f"Nvidia Nim API error (Attempt {attempt+1}/{max_retries}): {response.status} - {error_text}")
                            
                            if response.status >= 500 and attempt < max_retries - 1:
                                await asyncio.sleep(retry_delay)
                                retry_delay *= 2
                                continue
                            return

                        async for line in response.content:
                            if line:
                                line_text = line.decode('utf-8').strip()
                                if line_text.startswith("data: "):
                                    data_str = line_text[6:]
                                    if data_str == "[DONE]":
                                        break
                                    try:
                                        data = json.loads(data_str)
                                        if 'choices' in data and len(data['choices']) > 0:
                                            content = data['choices'][0]['delta'].get('content', '')
                                            if content:
                                                yield content
                                    except json.JSONDecodeError:
                                        continue
                        # If we reached here, success
                        return
            except Exception as e:
                logger.error(f"Error calling Nvidia Nim API (Stream, Attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    yield ""




    async def _generate_sql_with_nim(self, user_query: str, schema_context: str) -> Optional[str]:
        """Generate SQL using Nvidia Nim with retry logic for transient failures."""
        api_key = self._nvidia_api_key or os.getenv("NVIDIA_API_KEY") or os.getenv("NVIDIA_NIM_KEY")
        if not api_key:
            logger.warning("NVIDIA API key not configured")
            return None
            
        invoke_url = self._nvidia_nim_url or "https://integrate.api.nvidia.com/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "meta/llama-3.1-70b-instruct", 
            "messages": [
                {"role": "system", "content": schema_context},
                {"role": "user", "content": user_query}
            ],
            "max_tokens": 1024,
            "temperature": 0.0,
            "top_p": 1.0,
            "stream": False
        }

        max_retries = 3
        retry_delay = 1.0

        for attempt in range(max_retries):
            try:
                http_session = await self._get_http_session()
                # Reduced timeout from 300 to 60s for faster failure
                async with http_session.post(invoke_url, headers=headers, json=payload, timeout=60) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            logger.error(f"Nvidia Nim API error (Attempt {attempt+1}/{max_retries}): {response.status} - {error_text}")
                            
                            if response.status >= 500 and attempt < max_retries - 1:
                                await asyncio.sleep(retry_delay)
                                retry_delay *= 2
                                continue
                            return None
                        
                        data = await response.json()
                        if 'choices' in data and len(data['choices']) > 0:
                            sql_query = data['choices'][0]['message']['content'].strip()
                            if sql_query.startswith("```sql"):
                                sql_query = sql_query[6:]
                            if sql_query.startswith("```"):
                                sql_query = sql_query[3:]
                            if sql_query.endswith("```"):
                                sql_query = sql_query[:-3]
                            return sql_query.strip()
                        return None
            except asyncio.TimeoutError:
                logger.error(f"Nvidia Nim API request timed out (Attempt {attempt+1}/{max_retries})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    return None
            except Exception as e:
                logger.error(f"Error calling Nvidia Nim API (Attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    return None
        return None


    async def _generate_sql_correction(self, original_query: str, failed_sql: str, error_msg: str, schema_context: str) -> Optional[str]:
        """Generate a corrected SQL query based on the error message."""
        correction_prompt = (
            f"The previous SQL query failed to execute.\n"
            f"Original Request: {original_query}\n"
            f"Failed SQL: {failed_sql}\n"
            f"Error Message: {error_msg}\n\n"
            f"Task: Correct the SQL query to fix the error. Strictly check the schema for correct table and column names. "
            f"Return ONLY the corrected SQL query. Do NOT provide any explanation or mention table names in your response other than within the SQL block."
        )
        
        # Reuse the existing non-streaming generation method but with the correction prompt
        return await self._generate_sql_with_nim(correction_prompt, schema_context)

    async def _generate_sql_with_bedrock(self, user_query: str, schema_context: str) -> Optional[str]:
        """Generate SQL using Amazon Bedrock fallback."""
        if not self._aws_access_key_id or not self._aws_secret_access_key:
            logger.warning("AWS credentials not provided for Bedrock fallback")
            return None
            
        try:
            # Reusing client in __init__ would be better, but for now we'll 
            # at least offload the blocking call to a thread to avoid blocking event loop.
            def _invoke_bedrock():
                client = self._bedrock_client
                body = json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1024,
                    "messages": [
                        {"role": "user", "content": f"{schema_context}\n\nUser query: {user_query}"}
                    ],
                    "temperature": 0.0,
                    "top_p": 1.0,
                })
                
                response = client.invoke_model(
                    modelId=self._bedrock_model_id,
                    body=body
                )
                
                response_body = json.loads(response.get('body').read())
                
                if 'content' in response_body and len(response_body['content']) > 0:
                    sql_query = response_body['content'][0]['text'].strip()
                    if "```sql" in sql_query:
                        sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
                    elif "```" in sql_query:
                        sql_query = sql_query.split("```")[1].split("```")[0].strip()
                    return sql_query
                return None

            return await asyncio.to_thread(_invoke_bedrock)
        except Exception as e:
            logger.error(f"Error calling Amazon Bedrock API: {e}")
            return None

    async def refresh_schema(self) -> bool:
        """Refresh cached schema."""
        try:
            self._schema_cache = None
            if self.cache_manager:
                await self.cache_manager.clear_schema()
                # Also invalidate insights so they detect new tables on next run
                await self.cache_manager.redis.delete("bot:insight_pool_v3")
            logger.info("Schema and insights cache cleared")
            return True
        except Exception as e:
            logger.error(f"Error refreshing schema: {e}")
            return False

    async def _fast_llm_call(
        self, 
        prompt: str, 
        system_prompt: str = "You are a helpful assistant.", 
        temperature: float = 0.1,
        timeout: int = 30,
        max_retries: int = 3
    ) -> Optional[str]:
        """Simple, fast LLM call for non-SQL tasks."""
        # Use Nvidia Nim as primary for fast calls
        api_key = self._nvidia_api_key or os.getenv("NVIDIA_API_KEY") or os.getenv("NVIDIA_NIM_KEY")
        if api_key:
            invoke_url = self._nvidia_nim_url or "https://integrate.api.nvidia.com/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "meta/llama-3.1-70b-instruct",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": temperature,
                "top_p": 0.7,
                "max_tokens": 2000,
                "stream": False
            }
            
            retry_delay = 1.0

            for attempt in range(max_retries):
                try:
                    http_session = await self._get_http_session()
                    async with http_session.post(invoke_url, headers=headers, json=payload, timeout=timeout) as response:
                        if response.status == 200:
                            data = await response.json()
                            if 'choices' in data and len(data['choices']) > 0:
                                return data['choices'][0]['message'].get('content', '').strip()
                        else:
                            error_text = await response.text()
                            logger.error(f"Nvidia Nim _fast_llm_call error (Attempt {attempt+1}/{max_retries}): {response.status} - {error_text}")
                            if response.status >= 500 and attempt < max_retries - 1:
                                await asyncio.sleep(retry_delay)
                                retry_delay *= 2
                                continue
                except Exception as e:
                    logger.error(f"Error in _fast_llm_call NVIDIA attempt {attempt+1}/{max_retries}: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 2
                        continue
            
        # Fallback to Bedrock
        if self._bedrock_client:
            try:
                # Updated for Claude 3 Messages API
                body = json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 2000,
                    "system": system_prompt,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": temperature,
                    "top_p": 1.0,
                })
                
                # Offload blocking Boto3 call to thread
                def _invoke_sync():
                    return self._bedrock_client.invoke_model(
                        modelId=self._bedrock_model_id,
                        body=body
                    )
                
                response = await asyncio.to_thread(_invoke_sync)
                response_body = json.loads(response.get('body').read())
                
                if 'content' in response_body and len(response_body['content']) > 0:
                    return response_body['content'][0].get('text', '').strip()
            except Exception as e:
                logger.error(f"Error in _fast_llm_call Bedrock fallback: {e}")
                
        return None
