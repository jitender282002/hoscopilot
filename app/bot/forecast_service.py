import logging
import json
import asyncio
import re
from typing import Optional, Dict, Any, List
from uuid import UUID
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class ForecastService:
    """Service to handle the forecast flow: Intent Detection -> Forecast Engine -> Explain & Advise."""
    
    def __init__(self, chatbot_service):
        self.chatbot_service = chatbot_service
        # In a real app, this would be injected via DI
        from app.infrastructure.forecast.forecast_service import ForecastInfrastructureService
        self.infra_service = ForecastInfrastructureService(chatbot_service._db_url)

    async def detect_intent(self, user_query: str) -> Dict[str, Any]:
        """
        Detect if the user intent is for a forecast and extract parameters.
        Returns: {
            "intent": "forecast" | "query" | "clarify",
            "metric": str | None,
            "start_day": int | None,
            "end_day": int | None,
            "period_label": str | None
        }
        """
        prompt = f"""
        Analyze the following user query for forecasting intent.
        
        System Metrics:
        - revenue (also known as: collections, money, payments, income)
        - patients (also known as: people, visits, load, busy, OPD)
        - appointments (also known as: calendar, bookings)
        - charges (also known as: billings, gross charges, charges)
        - denials (also known as: denied amount, rejections)
        - ar (also known as: open ar, accounts receivable, outstanding balance, debt)
        
        Valid Intents:
        - forecast: if the user wants to predict the future.
        - query: if the user is asking about past or present data.
        - clarify: if the user wants a forecast but did NOT specify WHAT (metric) or WHEN (period).
        
        Return a JSON object:
        {{
            "intent": "forecast" | "query" | "clarify",
            "metric": "revenue" | "patients" | "appointments" | "charges" | "denials" | "ar" or null,
            "start_day": integer or null,
            "end_day": integer or null,
            "period_label": "e.g. next month, 20th month" or null
        }}
        
        Calculation Rules (Today is Day 0):
        - "next X months": start_day=0, end_day=X*30
        - "in the Xth month": start_day=(X-1)*30, end_day=X*30
        - "next quarter": start_day=0, end_day=90
        - "in next year": start_day=0, end_day=365
        - "in 20th month": start_day=570, end_day=600
        - "in 2nd week": start_day=7, end_day=14
        
        User Query: "{user_query}"
        """
        
        try:
            response_str = await self.chatbot_service._fast_llm_call(
                user_query, 
                prompt # Already contains the user_query due to f-string
            )
            
            if not response_str:
                logger.warning("Intent detection AI returned empty response")
                return {"intent": "query", "metric": None, "horizon_days": None, "period_label": None}

            # Clean response to ensure it's valid JSON
            json_match = re.search(r'\{.*\}', response_str, re.DOTALL)
            if json_match:
                extracted = json.loads(json_match.group(0))
                # Validation / Fallback
                if extracted.get("intent") == "forecast" and not extracted.get("metric"):
                    extracted["intent"] = "clarify"
                return extracted
                
            return {"intent": "query", "metric": None, "horizon_days": None, "period_label": None}
        except Exception as e:
            logger.error(f"Error Detecting Intent with AI: {e}")
            return {"intent": "query", "metric": None, "horizon_days": None, "period_label": None}

    async def run_forecast_engine(self, extraction: Dict[str, Any], mcp_session=None, schema_context: str=None) -> Dict[str, Any]:
        """
        Run the forecast projection based on AI extracted parameters.
        Now uses dynamic SQL generation via chatbot_service and MCP.
        """
        metric = extraction.get("metric") or "revenue"
        start_day = extraction.get("start_day") if extraction.get("start_day") is not None else 0
        end_day = extraction.get("end_day") or 30
        horizon_days = end_day - start_day
        period_label = extraction.get("period_label") or f"days {start_day} to {end_day}"
            
        # 1. Fetch historical data (Limit to last 90 days)
        lookback_days = 90 
        
        # Generative AI Step: Get SQL for historical data
        if schema_context and mcp_session:
            prompt = (
                f"I need to forecast '{metric}'. "
                f"Write a PostgreSQL query to fetch daily historical data for this metric for the last {lookback_days} days. "
                "The query MUST return exactly two columns: 'ds' (date) and 'y' (numeric value). "
                "Order by 'ds' ascending. Group by day if necessary. "
                "Strictly use the provided Schema. Find the most appropriate table (e.g. payments, visits, charges) and date column. "
                "CRITICAL: If the date/time column is stored as 'text' in the schema, you MUST cast it (e.g., column::timestamp) for date comparisons and ordering."
            )
            generated_sql = await self.chatbot_service._generate_sql_with_nim(prompt, schema_context)
            
            # Execute via MCP
            if generated_sql:
                try:
                    logger.info(f"Executing dynamic forecast query: {generated_sql}")
                    mcp_result = await mcp_session.call_tool("query", arguments={"sql": generated_sql})
                    
                    rows = []
                    if mcp_result.content:
                        text_content = "".join(c.text for c in mcp_result.content if hasattr(c, "text"))
                        try:
                            rows = json.loads(text_content)
                            if isinstance(rows, list):
                                df = pd.DataFrame(rows)
                                # Ensure columns are mapped or named correctly
                                # The AI was asked for 'ds' and 'y', but it might fail.
                                # Check if columns are present, else try to map 0->ds, 1->y
                                if not df.empty and 'ds' not in df.columns:
                                    # Fallback: assume first col is date, second is value
                                    df.columns = ['ds', 'y'] 
                            else:
                                logger.warning(f"Forecast query returned non-list: {rows}")
                                df = pd.DataFrame()
                        except json.JSONDecodeError:
                            logger.error("Failed to parse forecast query result")
                            df = pd.DataFrame()
                    else:
                        df = pd.DataFrame()
                        
                except Exception as e:
                    logger.error(f"Error executing dynamic forecast query: {e}")
                    # Fallback to empty df to trigger insufficient data error
                    df = pd.DataFrame()
            else:
                 df = pd.DataFrame()
        else:
             # Fallback to legacy infra if no mcp/schema (should not happen in new flow)
             df = await self.infra_service.get_historical_data(metric, days=lookback_days)

        # Standard Processing
        if df.empty or 'y' not in df.columns:
             # Try legacy fallback one last time if dynamic failed? 
             # Or just return error.
             pass 
             
        # Normalize types
        if not df.empty:
            if 'ds' in df.columns:
                df['ds'] = pd.to_datetime(df['ds'])
            if 'y' in df.columns:
                 df['y'] = pd.to_numeric(df['y'], errors='coerce').fillna(0)
        
        # 2. Perform projection
        y = df['y'].values
        x = np.arange(len(y))
        
        if len(y) < 2:
            return {
                "metric": metric,
                "period": period_label,
                "start_day": start_day,
                "end_day": end_day,
                "error": "Insufficient historical data for a reliable forecast."
            }

        z = np.polyfit(x, y, 1)
        p = np.poly1d(z)
        
        # Forecast for the specific slice [start_day, end_day]
        # next_x should represent the offsets from current time
        proj_x = np.arange(len(y) + start_day, len(y) + end_day)
        forecast_values = p(proj_x)
        
        # Non-negativity constraint for counts
        if metric in ['patients', 'appointments']:
            forecast_values = np.maximum(0, forecast_values)
            
        # Total projected for the SPECIFIC period
        total_projection = float(np.sum(forecast_values))
        final_rate = float(forecast_values[-1]) if len(forecast_values) > 0 else 0.0
        hist_avg = float(np.mean(y))
        curr_val = float(y[-1])

        # Round to int for count-based metrics
        if metric in ['patients', 'appointments']:
            total_projection = int(round(total_projection))
            final_rate = int(round(final_rate))
            hist_avg = int(round(hist_avg))
            curr_val = int(round(curr_val))
        else:
            total_projection = round(total_projection, 2)
            final_rate = round(final_rate, 2)
            hist_avg = round(hist_avg, 2)
            curr_val = round(curr_val, 2)
        
        # Confidence calculation (penalty for how far into the future we go)
        base_confidence = 0.85
        if end_day > len(y):
            penalty = (end_day / len(y)) * 0.1
            confidence = max(0.3, base_confidence - penalty)
        else:
            confidence = base_confidence

        results = {
            "metric": metric,
            "period": period_label,
            "start_day": start_day,
            "end_day": end_day,
            "historical_avg_daily": hist_avg,
            "current_daily_value": curr_val,
            "projected_total": total_projection,
            "projected_final_daily_rate": final_rate,
            "trend": "upward" if z[0] > 0 else "downward",
            "confidence": round(confidence, 2)
        }
        
        return results

    async def explain_and_advise(self, user_query: str, forecast_results: Dict[str, Any]) -> str:
        """
        Use LLaMA to explain the forecast results concisely.
        """
        results_json = json.dumps(forecast_results, indent=2)
        
        prompt = f"""
        The user asked: "{user_query}"
        
        Forecast Results:
        {results_json}
        
        Respond with an extremely concise, 1-sentence summary focusing on the TOTAL projected amount.
        Format: "Total projected [Metric] for [Period] is [Total Value] ([Trend] trend)."
        """
        
        try:
            explanation = await self.chatbot_service._fast_llm_call(
                f"Explain this forecast results JSON: {results_json}",
                "You are an expert financial and operational advisor. Respond with ONLY the 1-sentence summary. No preambles, no filler. Use format: 'Total projected [Metric] for [Period] is [Total Value] ([Trend] trend).' Rule: If metric is 'ar', expand it to 'New Open AR (Uncollected Charges)'."
            )
            return explanation or "Forecast generated, but explanation failed."
        except Exception as e:
            logger.error(f"Error generating explanation: {e}")
            return "I have generated the forecast but encountered an error while analyzing it."
