"""
Free API tools - No API key required!
"""
import httpx
from typing import Any, Dict
from ..base import Tool, ToolResult


class WeatherTool(Tool):
    """Get weather for any city"""
    
    @property
    def name(self) -> str:
        return "get_weather"
    
    @property
    def description(self) -> str:
        return "Get current weather for any city in the world."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name (e.g., 'London', 'New York')"}
            },
            "required": ["city"]
        }
    
    async def execute(self, city: str, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"https://wttr.in/{city}?format=j1")
                data = response.json()
                
                current = data.get("current_condition", [{}])[0]
                weather = f"""Weather in {city}:
Temperature: {current.get('temp_C', '?')}°C / {current.get('temp_F', '?')}°F
Feels like: {current.get('FeelsLikeC', '?')}°C
Humidity: {current.get('humidity', '?')}%
Wind: {current.get('windspeedKmph', '?')} km/h {current.get('winddir16Point', '?')}
Description: {current.get('weatherDesc', [{}])[0].get('value', '?')}"""
                
                return ToolResult(True, weather)
        except Exception as e:
            return ToolResult(False, "", str(e))


class DictionaryTool(Tool):
    """Define any word"""
    
    @property
    def name(self) -> str:
        return "define_word"
    
    @property
    def description(self) -> str:
        return "Get the definition of any English word."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "word": {"type": "string", "description": "Word to define"}
            },
            "required": ["word"]
        }
    
    async def execute(self, word: str, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}")
                
                if response.status_code != 200:
                    return ToolResult(False, "", f"Word not found: {word}")
                
                data = response.json()
                entry = data[0]
                
                result = f"**{entry['word']}**"
                if 'phonetic' in entry:
                    result += f"\nPhonetic: {entry['phonetic']}"
                
                for meaning in entry.get('meanings', [])[:3]:
                    result += f"\n\n*{meaning['partOfSpeech']}*"
                    for defn in meaning.get('definitions', [])[:2]:
                        result += f"\n- {defn['definition']}"
                        if 'example' in defn:
                            result += f"\n  Example: \"{defn['example']}\""
                
                return ToolResult(True, result)
        except Exception as e:
            return ToolResult(False, "", str(e))


class StockTool(Tool):
    """Get stock prices"""
    
    @property
    def name(self) -> str:
        return "get_stock_price"
    
    @property
    def description(self) -> str:
        return "Get current stock price for a ticker symbol (e.g., AAPL, GOOGL, TSLA)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"}
            },
            "required": ["symbol"]
        }
    
    async def execute(self, symbol: str, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
                    headers={"User-Agent": "Mozilla/5.0"}
                )
                data = response.json()
                
                result_data = data.get("chart", {}).get("result", [{}])[0]
                meta = result_data.get("meta", {})
                
                price = meta.get("regularMarketPrice", "N/A")
                prev_close = meta.get("previousClose", "N/A")
                currency = meta.get("currency", "USD")
                
                change = ""
                if price != "N/A" and prev_close != "N/A":
                    diff = price - prev_close
                    pct = (diff / prev_close) * 100
                    change = f"\nChange: {'+' if diff >= 0 else ''}{diff:.2f} ({'+' if pct >= 0 else ''}{pct:.2f}%)"
                
                result = f"**{symbol.upper()}**\nPrice: {price} {currency}\nPrevious Close: {prev_close}{change}"
                
                return ToolResult(True, result)
        except Exception as e:
            return ToolResult(False, "", str(e))


class NASATool(Tool):
    """NASA Picture of the Day"""
    
    @property
    def name(self) -> str:
        return "nasa_picture_of_day"
    
    @property
    def description(self) -> str:
        return "Get NASA's Astronomy Picture of the Day."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY")
                data = response.json()
                
                result = f"""**{data.get('title', 'N/A')}**
Date: {data.get('date', 'N/A')}

{data.get('explanation', 'N/A')}

Image URL: {data.get('url', 'N/A')}"""
                
                return ToolResult(True, result)
        except Exception as e:
            return ToolResult(False, "", str(e))


class QRCodeTool(Tool):
    """Generate QR codes"""
    
    @property
    def name(self) -> str:
        return "generate_qr_code"
    
    @property
    def description(self) -> str:
        return "Generate a QR code for any text or URL."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text or URL to encode"}
            },
            "required": ["text"]
        }
    
    async def execute(self, text: str, **kwargs) -> ToolResult:
        url = f"https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={text}"
        return ToolResult(True, f"QR Code URL: {url}\n\nYou can open this URL to see/download the QR code.")


class CurrencyTool(Tool):
    """Currency exchange rates"""
    
    @property
    def name(self) -> str:
        return "exchange_rate"
    
    @property
    def description(self) -> str:
        return "Get currency exchange rates (e.g., USD to EUR)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "from_currency": {"type": "string", "description": "Source currency code (e.g., USD)"},
                "to_currency": {"type": "string", "description": "Target currency code (e.g., EUR)"}
            },
            "required": ["from_currency", "to_currency"]
        }
    
    async def execute(self, from_currency: str, to_currency: str, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"https://api.exchangerate-api.com/v4/latest/{from_currency.upper()}")
                data = response.json()
                
                rate = data.get("rates", {}).get(to_currency.upper())
                if not rate:
                    return ToolResult(False, "", f"Currency not found: {to_currency}")
                
                result = f"Exchange Rate: 1 {from_currency.upper()} = {rate} {to_currency.upper()}"
                return ToolResult(True, result)
        except Exception as e:
            return ToolResult(False, "", str(e))


class IPInfoTool(Tool):
    """Get IP address information"""
    
    @property
    def name(self) -> str:
        return "ip_info"
    
    @property
    def description(self) -> str:
        return "Get information about an IP address (or your own IP if none specified)."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "ip": {"type": "string", "description": "IP address (leave empty for your own IP)", "default": ""}
            }
        }
    
    async def execute(self, ip: str = "", **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = f"https://ipapi.co/{ip}/json/" if ip else "https://ipapi.co/json/"
                response = await client.get(url)
                data = response.json()
                
                result = f"""IP: {data.get('ip', 'N/A')}
Location: {data.get('city', 'N/A')}, {data.get('region', 'N/A')}, {data.get('country_name', 'N/A')}
Timezone: {data.get('timezone', 'N/A')}
ISP: {data.get('org', 'N/A')}"""
                
                return ToolResult(True, result)
        except Exception as e:
            return ToolResult(False, "", str(e))


class JokeTool(Tool):
    """Get random jokes"""
    
    @property
    def name(self) -> str:
        return "get_joke"
    
    @property
    def description(self) -> str:
        return "Get a random joke."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://official-joke-api.appspot.com/random_joke")
                data = response.json()
                
                return ToolResult(True, f"{data.get('setup', '')}\n\n{data.get('punchline', '')}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class CatFactTool(Tool):
    """Get random cat facts"""
    
    @property
    def name(self) -> str:
        return "get_cat_fact"
    
    @property
    def description(self) -> str:
        return "Get a random cat fact."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://catfact.ninja/fact")
                data = response.json()
                
                return ToolResult(True, data.get("fact", "No fact found"))
        except Exception as e:
            return ToolResult(False, "", str(e))


class DogImageTool(Tool):
    """Get random dog images"""
    
    @property
    def name(self) -> str:
        return "get_dog_image"
    
    @property
    def description(self) -> str:
        return "Get a random dog image URL."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://dog.ceo/api/breeds/image/random")
                data = response.json()
                
                return ToolResult(True, f"Random dog image: {data.get('message', 'No image')}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class AdviceTool(Tool):
    """Get random advice"""
    
    @property
    def name(self) -> str:
        return "get_advice"
    
    @property
    def description(self) -> str:
        return "Get random advice."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://api.adviceslip.com/advice")
                data = response.json()
                
                return ToolResult(True, data.get("slip", {}).get("advice", "No advice found"))
        except Exception as e:
            return ToolResult(False, "", str(e))


class BoredTool(Tool):
    """Get activity suggestions when bored"""
    
    @property
    def name(self) -> str:
        return "get_activity"
    
    @property
    def description(self) -> str:
        return "Get a random activity suggestion when bored."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {"type": "object", "properties": {}}
    
    async def execute(self, **kwargs) -> ToolResult:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://www.boredapi.com/api/activity")
                data = response.json()
                
                return ToolResult(True, f"Try this: {data.get('activity', 'No activity found')}")
        except Exception as e:
            return ToolResult(False, "", str(e))
