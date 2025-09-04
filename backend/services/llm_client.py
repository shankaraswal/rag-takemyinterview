"""
LLM client service for question generation with configurable providers
"""
import logging
import asyncio
from typing import Dict, Any, Optional, List, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"  # For future local model support


@dataclass
class LLMConfig:
    """Configuration for LLM providers"""
    provider: LLMProvider
    model_name: str
    temperature: float = 0.7
    max_tokens: int = 2000
    timeout: int = 60
    retry_attempts: int = 3
    api_key: Optional[str] = None


class LLMResponse(BaseModel):
    """Structured LLM response"""
    content: str
    provider: str
    model: str
    tokens_used: Optional[int] = None
    processing_time: float
    success: bool = True
    error_message: Optional[str] = None


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = None
        
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the LLM client"""
        pass
    
    @abstractmethod
    async def generate_text(self, 
                           prompt: str, 
                           system_message: Optional[str] = None,
                           **kwargs) -> LLMResponse:
        """Generate text using the LLM"""
        pass
    
    @abstractmethod
    async def generate_structured(self, 
                                 prompt: str,
                                 schema: BaseModel,
                                 system_message: Optional[str] = None,
                                 **kwargs) -> LLMResponse:
        """Generate structured output using the LLM"""
        pass


class OpenAIClient(BaseLLMClient):
    """OpenAI LLM client implementation"""
    
    async def initialize(self) -> bool:
        """Initialize OpenAI client"""
        try:
            api_key = self.config.api_key or settings.OPENAI_API_KEY
            if not api_key:
                logger.error("OpenAI API key not provided")
                return False
            
            self.client = ChatOpenAI(
                model=self.config.model_name,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout,
                api_key=api_key
            )
            
            # Test the connection
            test_response = await self.client.ainvoke([
                HumanMessage(content="Hello, this is a test message.")
            ])
            
            logger.info(f"OpenAI client initialized successfully with model: {self.config.model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            return False
    
    async def generate_text(self, 
                           prompt: str, 
                           system_message: Optional[str] = None,
                           **kwargs) -> LLMResponse:
        """Generate text using OpenAI"""
        import time
        start_time = time.time()
        
        try:
            messages = []
            if system_message:
                messages.append(SystemMessage(content=system_message))
            messages.append(HumanMessage(content=prompt))
            
            response = await self.client.ainvoke(messages)
            
            processing_time = time.time() - start_time
            
            return LLMResponse(
                content=response.content,
                provider=self.config.provider.value,
                model=self.config.model_name,
                tokens_used=getattr(response, 'usage', {}).get('total_tokens'),
                processing_time=processing_time,
                success=True
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"OpenAI text generation failed: {e}")
            
            return LLMResponse(
                content="",
                provider=self.config.provider.value,
                model=self.config.model_name,
                processing_time=processing_time,
                success=False,
                error_message=str(e)
            )
    
    async def generate_structured(self, 
                                 prompt: str,
                                 schema: BaseModel,
                                 system_message: Optional[str] = None,
                                 **kwargs) -> LLMResponse:
        """Generate structured output using OpenAI"""
        import time
        start_time = time.time()
        
        try:
            # Create parser for the schema
            parser = JsonOutputParser(pydantic_object=schema)
            
            # Add format instructions to the prompt
            format_instructions = parser.get_format_instructions()
            enhanced_prompt = f"{prompt}\n\n{format_instructions}"
            
            messages = []
            if system_message:
                messages.append(SystemMessage(content=system_message))
            messages.append(HumanMessage(content=enhanced_prompt))
            
            response = await self.client.ainvoke(messages)
            
            # Parse the structured output
            parsed_output = parser.parse(response.content)
            
            processing_time = time.time() - start_time
            
            return LLMResponse(
                content=str(parsed_output),
                provider=self.config.provider.value,
                model=self.config.model_name,
                tokens_used=getattr(response, 'usage', {}).get('total_tokens'),
                processing_time=processing_time,
                success=True
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"OpenAI structured generation failed: {e}")
            
            return LLMResponse(
                content="",
                provider=self.config.provider.value,
                model=self.config.model_name,
                processing_time=processing_time,
                success=False,
                error_message=str(e)
            )


class AnthropicClient(BaseLLMClient):
    """Anthropic LLM client implementation"""
    
    async def initialize(self) -> bool:
        """Initialize Anthropic client"""
        try:
            api_key = self.config.api_key or settings.ANTHROPIC_API_KEY
            if not api_key:
                logger.error("Anthropic API key not provided")
                return False
            
            self.client = ChatAnthropic(
                model=self.config.model_name,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout,
                api_key=api_key
            )
            
            # Test the connection
            test_response = await self.client.ainvoke([
                HumanMessage(content="Hello, this is a test message.")
            ])
            
            logger.info(f"Anthropic client initialized successfully with model: {self.config.model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Anthropic client: {e}")
            return False
    
    async def generate_text(self, 
                           prompt: str, 
                           system_message: Optional[str] = None,
                           **kwargs) -> LLMResponse:
        """Generate text using Anthropic"""
        import time
        start_time = time.time()
        
        try:
            messages = []
            if system_message:
                messages.append(SystemMessage(content=system_message))
            messages.append(HumanMessage(content=prompt))
            
            response = await self.client.ainvoke(messages)
            
            processing_time = time.time() - start_time
            
            return LLMResponse(
                content=response.content,
                provider=self.config.provider.value,
                model=self.config.model_name,
                tokens_used=getattr(response, 'usage', {}).get('total_tokens'),
                processing_time=processing_time,
                success=True
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Anthropic text generation failed: {e}")
            
            return LLMResponse(
                content="",
                provider=self.config.provider.value,
                model=self.config.model_name,
                processing_time=processing_time,
                success=False,
                error_message=str(e)
            )
    
    async def generate_structured(self, 
                                 prompt: str,
                                 schema: BaseModel,
                                 system_message: Optional[str] = None,
                                 **kwargs) -> LLMResponse:
        """Generate structured output using Anthropic"""
        import time
        start_time = time.time()
        
        try:
            # Create parser for the schema
            parser = JsonOutputParser(pydantic_object=schema)
            
            # Add format instructions to the prompt
            format_instructions = parser.get_format_instructions()
            enhanced_prompt = f"{prompt}\n\n{format_instructions}"
            
            messages = []
            if system_message:
                messages.append(SystemMessage(content=system_message))
            messages.append(HumanMessage(content=enhanced_prompt))
            
            response = await self.client.ainvoke(messages)
            
            # Parse the structured output
            parsed_output = parser.parse(response.content)
            
            processing_time = time.time() - start_time
            
            return LLMResponse(
                content=str(parsed_output),
                provider=self.config.provider.value,
                model=self.config.model_name,
                tokens_used=getattr(response, 'usage', {}).get('total_tokens'),
                processing_time=processing_time,
                success=True
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Anthropic structured generation failed: {e}")
            
            return LLMResponse(
                content="",
                provider=self.config.provider.value,
                model=self.config.model_name,
                processing_time=processing_time,
                success=False,
                error_message=str(e)
            )


class LLMClientManager:
    """Manager for multiple LLM clients with fallback support"""
    
    def __init__(self):
        self.clients: Dict[LLMProvider, BaseLLMClient] = {}
        self.default_configs = {
            LLMProvider.OPENAI: LLMConfig(
                provider=LLMProvider.OPENAI,
                model_name="gpt-3.5-turbo",
                temperature=0.7,
                max_tokens=2000
            ),
            LLMProvider.ANTHROPIC: LLMConfig(
                provider=LLMProvider.ANTHROPIC,
                model_name="claude-3-haiku-20240307",
                temperature=0.7,
                max_tokens=2000
            )
        }
        self.initialized_providers: List[LLMProvider] = []
    
    async def initialize_provider(self, 
                                 provider: LLMProvider, 
                                 config: Optional[LLMConfig] = None) -> bool:
        """Initialize a specific LLM provider"""
        try:
            if config is None:
                config = self.default_configs.get(provider)
                if config is None:
                    logger.error(f"No default config for provider: {provider}")
                    return False
            
            # Create client based on provider
            if provider == LLMProvider.OPENAI:
                client = OpenAIClient(config)
            elif provider == LLMProvider.ANTHROPIC:
                client = AnthropicClient(config)
            else:
                logger.error(f"Unsupported provider: {provider}")
                return False
            
            # Initialize the client
            if await client.initialize():
                self.clients[provider] = client
                self.initialized_providers.append(provider)
                logger.info(f"Successfully initialized {provider} client")
                return True
            else:
                logger.error(f"Failed to initialize {provider} client")
                return False
                
        except Exception as e:
            logger.error(f"Error initializing {provider} client: {e}")
            return False
    
    async def initialize_all(self) -> List[LLMProvider]:
        """Initialize all available providers"""
        initialized = []
        
        for provider in LLMProvider:
            if provider == LLMProvider.LOCAL:  # Skip local for now
                continue
                
            if await self.initialize_provider(provider):
                initialized.append(provider)
        
        logger.info(f"Initialized {len(initialized)} LLM providers: {initialized}")
        return initialized
    
    def get_client(self, provider: LLMProvider) -> Optional[BaseLLMClient]:
        """Get a specific LLM client"""
        return self.clients.get(provider)
    
    def get_available_providers(self) -> List[LLMProvider]:
        """Get list of available providers"""
        return self.initialized_providers.copy()
    
    async def generate_with_fallback(self, 
                                   prompt: str,
                                   system_message: Optional[str] = None,
                                   preferred_provider: Optional[LLMProvider] = None,
                                   **kwargs) -> LLMResponse:
        """Generate text with automatic fallback to other providers"""
        
        # Determine provider order
        providers_to_try = []
        if preferred_provider and preferred_provider in self.initialized_providers:
            providers_to_try.append(preferred_provider)
        
        # Add remaining providers
        for provider in self.initialized_providers:
            if provider not in providers_to_try:
                providers_to_try.append(provider)
        
        if not providers_to_try:
            return LLMResponse(
                content="",
                provider="none",
                model="none",
                processing_time=0.0,
                success=False,
                error_message="No LLM providers available"
            )
        
        # Try each provider
        last_error = None
        for provider in providers_to_try:
            try:
                client = self.clients[provider]
                response = await client.generate_text(prompt, system_message, **kwargs)
                
                if response.success:
                    logger.info(f"Successfully generated text using {provider}")
                    return response
                else:
                    last_error = response.error_message
                    logger.warning(f"Provider {provider} failed: {response.error_message}")
                    
            except Exception as e:
                last_error = str(e)
                logger.error(f"Error with provider {provider}: {e}")
        
        # All providers failed
        return LLMResponse(
            content="",
            provider="failed",
            model="failed",
            processing_time=0.0,
            success=False,
            error_message=f"All providers failed. Last error: {last_error}"
        )
    
    async def generate_structured_with_fallback(self, 
                                              prompt: str,
                                              schema: BaseModel,
                                              system_message: Optional[str] = None,
                                              preferred_provider: Optional[LLMProvider] = None,
                                              **kwargs) -> LLMResponse:
        """Generate structured output with automatic fallback"""
        
        # Determine provider order
        providers_to_try = []
        if preferred_provider and preferred_provider in self.initialized_providers:
            providers_to_try.append(preferred_provider)
        
        # Add remaining providers
        for provider in self.initialized_providers:
            if provider not in providers_to_try:
                providers_to_try.append(provider)
        
        if not providers_to_try:
            return LLMResponse(
                content="",
                provider="none",
                model="none",
                processing_time=0.0,
                success=False,
                error_message="No LLM providers available"
            )
        
        # Try each provider
        last_error = None
        for provider in providers_to_try:
            try:
                client = self.clients[provider]
                response = await client.generate_structured(prompt, schema, system_message, **kwargs)
                
                if response.success:
                    logger.info(f"Successfully generated structured output using {provider}")
                    return response
                else:
                    last_error = response.error_message
                    logger.warning(f"Provider {provider} failed: {response.error_message}")
                    
            except Exception as e:
                last_error = str(e)
                logger.error(f"Error with provider {provider}: {e}")
        
        # All providers failed
        return LLMResponse(
            content="",
            provider="failed",
            model="failed",
            processing_time=0.0,
            success=False,
            error_message=f"All providers failed. Last error: {last_error}"
        )


# Global LLM client manager instance
llm_manager = LLMClientManager()