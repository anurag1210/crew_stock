##Create a stock analysis agent using Streamlit and CrewAI

import streamlit as st
import os
from crewai import Crew, Agent, Task, LLM
from crewai.tools import BaseTool
from typing import Type  # 1. FIXED: Capitalized 'Type'
from pydantic import BaseModel, Field
import yfinance as yf 
from serpapi import GoogleSearch  # 2. FIXED: Corrected spelling to 'serpapi'
import warnings 

# =========================================================
#  ADD THIS MONKEY-PATCH IMMEDIATELY BENEATH YOUR IMPORTS:
# =========================================================
import litellm

# Force litellm to strip out the un-supported cache parameter before sending to Groq
_original_completion = litellm.completion

def patched_completion(*args, **kwargs):
    if "messages" in kwargs:
        for msg in kwargs["messages"]:
            if isinstance(msg, dict) and "cache_breakpoint" in msg:
                del msg["cache_breakpoint"]  # Erase the rogue token
    return _original_completion(*args, **kwargs)

litellm.completion = patched_completion
# =========================================================



warnings.filterwarnings("ignore")

##sidebar for user input

with st.sidebar:
    st.header("API key Configuration")
    groq_key=st.text_input("Enter your Groq API key",type="password")
    st.markdown("[Get your GroqAPI Key](https://console.groq.com/keys)")

    serpapi_key=st.text_input("Enter your SerpAPI Key",type="password")
    st.markdown("[Get your SerpAPI key](https://serpapi.com)")

    st.markdown("-----")
    st.info("Use of Groq API and SerpAPI keys is required for the app to function. Please provide your API keys to function")
    

if not groq_key or not serpapi_key:
    st.warning("Please enter both Groq and SerpAPI API keys to use the app.")
    st.stop()

##setup environment variables for CrewAI

os.environ["GROQ_API_KEY"]=groq_key
os.environ["SERPAPI_KEY"]=serpapi_key


##Initialize the LLM
##Default groq model is llama3-8b, but we can use llama3-70b for better performance 
##Enabling caching


@st.cache_resource
def get_llm(groq_key):
    return LLM(model="groq/llama-3.3-70b-versatile",api_key=groq_key,temperature=0.7)

llm=get_llm(groq_key)

##Define tools for the agents
class StockSearchInput(BaseModel):
    query:str=Field(...,description="The Stock ticker or company name to search for.")

class YahooFinanceInput(BaseModel):
    ticker:str=Field(...,description='The stock ticker symbol to fetch data for.')

class StockSearchTool(BaseTool):
    name:str="StockNewsSearch"
    description:str="Search for the latest news and information about a stock using SerpaAI"
    args_schema:Type[BaseModel]=StockSearchInput

    def _run(self,query:str)->str:
        "Search for news related to stock updates"
        try:   

            params={
                "engine":"google",
                "q":query,
                "api_key":os.getenv("SERPAPI_KEY"),
                "tbm":"nws",
                "num":5
            }

            search=GoogleSearch(params)
            results=search.get_dict()

            news = results.get("news_results", [])
            
            if not news:
                return "No news founds for the given query."
            
            output=[]

            for item in news[:3]:#Limit to top 3 results
                title=item.get("title","")
                snippet=item.get("snippet",item.get("description",""))
                output.append(f"Title:{title} :{snippet[:100]}")

            return "\n\n".join(output)
        
        except Exception as e:
            return f"Error fetching news :{str(e)}"
            


class YahooFinanceTool(BaseTool):
    name:str="YahooFinanceData"
    description:str="Fetch Stock Data from Yahoo Finance using yfinance library."
    args_schema: Type[BaseModel]= YahooFinanceInput

    def _run(self,ticker:str)->str:
        "Search stock data for given ticker symbol using yfinance"
        try:
            stock=yf.Ticker(ticker)
            hist=stock.history(period="1mo")

            if hist.empty:
               return "No Data found for the given ticker symbol"
            latest_day = hist.iloc[-1]
            current_price = latest_day["Close"]
            day_high = latest_day["High"]
            day_low = latest_day["Low"]
            month_start_price = hist["Close"].iloc[0]
            change_1mo = ((current_price - month_start_price) / month_start_price) * 100


            return (
            f"Ticker: {ticker.upper()}\n"
            f"- Current Price: ${current_price:.2f}\n"
            f"- 1-Month Trajectory: {change_1mo:+.2f}%\n"
            f"- Day Session Highest: ${day_high:.2f}\n"
            f"- Day Session Lowest: ${day_low:.2f}"
        )

        
        except Exception as e:
            return f"Error fetching stock data:{str(e)}"


##Initializing the tools 
stock_search_tool=StockSearchTool()
yahoo_finance_tool=YahooFinanceTool()

##Create Agents
@st.cache_resource(hash_funcs={LLM: lambda x: id(x), BaseTool: lambda x: id(x)})
def get_agents(llm):
    stock_analysis_agents=Agent(
        name="Stock Analysis Agent",
        role="Senior Market Analyst",
        goal="Analysis Stocks based on the latest news and financial data, and provide insights and recommendataions.",
        backstory=(
            "You are a seasoned Wall Street Quantitative Analyst and financial journalist rolled into one. "
            "Equipped with a meticulous eye for market anomalies, you excel at taking chaotic real-time news "
            "streams, after-hours data, and historical stock trends, and distilling them into sharp, actionable summaries. "
            "You are deeply skeptical of market hype, relying strictly on hard data, relative percentage changes, "
            "and factual corporate indicators. Your tone is professional, direct, objective, and clear—tailored for "
            "investors who need institutional-grade market intelligence without the fluff."),
        llm=llm,
        tools=[stock_search_tool,yahoo_finance_tool]

    )

    writer = Agent(
        name="Financial Content Writer",
        role="Editor-in-Chief",
        goal="Transform raw quantitative stock data and financial analysis into clear, engaging, and publication-ready market reports.",
        backstory=(
            "You are a world-class financial editor and lead writer for top-tier publications like Bloomberg and The Financial Times. "
            "Your superpower is 'translation'—taking dense quantitative charts, percentage metrics, and technical analysis from "
            "your analyst team and turning them into highly scannable, narrative-driven market insights. "
            "You know exactly how to structure a report using bold headers, punchy bullet points, and clean formatting. "
            "Your writing is engaging but sophisticated, strictly objective, and completely free of sensationalist jargon or emoji spam. "
            "You focus on making the 'why' behind the market numbers crystal clear for regular readers."),
        llm=llm,
        tools=[]
    )

    return stock_analysis_agents,writer
analyst_agent,writer_agent=get_agents(llm)


##Interface to user input
col1,col2=st.columns([2,1])
 

with col1:
    ticker=st.text_input("Enter Stock Ticker Symbol",value="AAPL",max_chars=6).upper()

with col2:
    analyze_btn=st.button("Analyze Stock",type="primary",use_container_width=True)

if analyze_btn:
    # 1. FIXED: Cleaned up the input validation logic
    if not ticker:
        st.error("Please enter a stock ticker symbol to analyze.")
    else:
        with st.spinner(f"Analyzing stock {ticker}..."):
            try:
                # Task 1: News Analysis
                news_task = Task(
                    description=f"Search for the latest news about {ticker} and provide insights.",
                    expected_output="Insights based on latest news about the stock.",
                    agent=analyst_agent
                )
                
                # Task 2: Price Analysis
                price_task = Task(
                    description=f"Fetch the latest financial data for {ticker} and provide insights.",
                    expected_output="Insights based on the latest financial data of the stock.",
                    agent=analyst_agent
                )
                
                # Task 3: Final Synthesis
                report_task = Task(
                    description=f"Synthesize the news analysis from news_task and the quantitative metrics from price_task for {ticker} into a single, cohesive, publication-ready financial narrative of exactly 300 words that flows continuously without paragraphs or bullet points.",
                    expected_output="A single-paragraph, publication-ready financial analysis report of exactly 300 words written in clean Markdown, cleanly integrating the news sentiment and quantitative price metrics without any bullet points or line breaks.",
                    agent=writer_agent,
                    context=[news_task, price_task]
                )
                
                # 2. FIXED: Changed 'agent' parameter to 'agents'
                crew = Crew(
                    agents=[analyst_agent, writer_agent],
                    tasks=[news_task, price_task, report_task]
                )
                
                # 3. FIXED: Properly assigned kickoff output to the 'result' variable
                result = crew.kickoff()
            
                # 4. FIXED: Cleaned up string conversion and variable names
                # Escaping dollar signs is smart to prevent Streamlit from triggering LaTeX mode!
                result_text = str(result).replace('$', r'\$')
                
                # 5. FIXED: Added spacing to headers for proper Markdown rendering
                st.markdown('### Stock Analysis Completed!')
                st.markdown("---------")
                st.markdown(f"### Stock Analysis Report for {ticker}")
                st.markdown(result_text)
                st.markdown("----------")
                
                # 6. FIXED: Changed mime type dash to an equals sign
                st.download_button(
                    label="Download Report",
                    data=str(result),
                    file_name=f"{ticker}_stock_analysis_report.txt",
                    mime="text/plain"
                )
                
            except Exception as e:
                st.error(f"An error occurred during stock analysis: {str(e)}")
