import boto3
import json
import os
import base64
from dotenv import load_dotenv
from botocore.config import Config

load_dotenv()

MODEL_ID = 'us.amazon.nova-2-lite-v1:0'

TOOLS = [
    {
        "toolSpec": {
            "name": "validate_transaction",
            "description": "Validate that a parsed transaction has consistent numbers (quantity * unit_price = total). Fix any inconsistencies.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "enum": ["purchase", "sale", "expense"]},
                        "item": {"type": "string"},
                        "quantity": {"type": "number"},
                        "unit_price": {"type": "number"},
                        "total": {"type": "number"},
                        "payment_method": {"type": "string", "enum": ["cash", "mpesa", "credit"]}
                    },
                    "required": ["type", "item", "quantity", "unit_price", "total", "payment_method"]
                }
            }
        }
    },
    {
        "toolSpec": {
            "name": "categorize_business",
            "description": "Categorize the business type based on items traded and suggest a business category.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of items from the transactions"
                        }
                    },
                    "required": ["items"]
                }
            }
        }
    },
    {
        "toolSpec": {
            "name": "assess_profitability",
            "description": "Assess profitability of transactions by comparing purchase costs to sale revenue.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "total_cost": {"type": "number", "description": "Total purchase/expense cost"},
                        "total_revenue": {"type": "number", "description": "Total sale revenue"},
                        "items_sold": {"type": "integer"},
                        "items_purchased": {"type": "integer"}
                    },
                    "required": ["total_cost", "total_revenue"]
                }
            }
        }
    }
]

SYSTEM_PROMPT = """You are a financial transaction parser for Kenyan informal traders.
Your job is to extract structured transaction data from natural language, then validate and analyze it.

ALWAYS use the tools in this order:
1. First, call validate_transaction for EACH transaction you extract
2. Then call categorize_business with all items
3. Finally call assess_profitability with the totals

Common Kenyan terms:
- "Bob" = shillings/KES
- "Nilinunua" = I bought
- "Nimemaliza kuuza" = I finished selling
- M-Pesa = mobile money

Be precise with numbers. If payment method isn't mentioned, default to "cash"."""


def _handle_tool(name, tool_input):
    """Execute tool logic and return result."""
    if name == "validate_transaction":
        qty = tool_input.get("quantity", 0)
        unit = tool_input.get("unit_price", 0)
        total = tool_input.get("total", 0)
        expected = qty * unit
        valid = abs(expected - total) < 1
        if not valid and qty > 0 and unit > 0:
            tool_input["total"] = expected
        return {
            "valid": valid or (qty > 0 and unit > 0),
            "corrected_total": tool_input["total"],
            "transaction": tool_input
        }
    elif name == "categorize_business":
        items = [i.lower() for i in tool_input.get("items", [])]
        produce = {"tomatoes", "onions", "potatoes", "cabbage", "spinach", "carrots",
                   "pineapples", "mangoes", "bananas", "avocados", "oranges", "sukuma"}
        clothing = {"shirts", "dresses", "shoes", "fabric", "clothes"}
        if any(i in produce for i in items):
            category = "Fresh Produce Trading"
        elif any(i in clothing for i in items):
            category = "Clothing & Textiles"
        else:
            category = "General Merchandise"
        return {"category": category, "items_analyzed": items}
    elif name == "assess_profitability":
        cost = tool_input.get("total_cost", 0)
        revenue = tool_input.get("total_revenue", 0)
        profit = revenue - cost
        margin = (profit / revenue * 100) if revenue > 0 else 0
        if margin > 30:
            advice = "Excellent margins. Consider reinvesting profits to increase stock."
        elif margin > 15:
            advice = "Healthy margins. Look for bulk purchase discounts to improve further."
        elif margin > 0:
            advice = "Thin margins. Consider negotiating better supplier prices or adjusting sale prices."
        else:
            advice = "Operating at a loss. Review pricing strategy urgently."
        return {
            "profit": profit,
            "margin": round(margin, 1),
            "advice": advice
        }
    return {"error": "Unknown tool"}


class NovaParser:
    def __init__(self):
        self.bedrock = boto3.client(
            'bedrock-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1'),
            config=Config(read_timeout=120)
        )

    def parse_transaction(self, text):
        """Agentic multi-step transaction parsing with tool use."""
        messages = [
            {
                'role': 'user',
                'content': [{'text': f'Parse this transaction and analyze it using all available tools:\n\n"{text}"'}]
            }
        ]

        tool_results = []
        validated_transactions = []
        business_category = None
        profitability = None
        max_iterations = 10

        try:
            for _ in range(max_iterations):
                response = self.bedrock.converse(
                    modelId=MODEL_ID,
                    system=[{'text': SYSTEM_PROMPT}],
                    messages=messages,
                    toolConfig={'tools': TOOLS},
                    inferenceConfig={'temperature': 0.1, 'maxTokens': 2000}
                )

                assistant_msg = response['output']['message']
                messages.append(assistant_msg)
                stop_reason = response.get('stopReason', 'end_turn')

                if stop_reason == 'tool_use':
                    tool_result_contents = []
                    for block in assistant_msg['content']:
                        if 'toolUse' in block:
                            tool = block['toolUse']
                            result = _handle_tool(tool['name'], tool['input'])

                            if tool['name'] == 'validate_transaction' and result.get('valid'):
                                validated_transactions.append(result['transaction'])
                            elif tool['name'] == 'categorize_business':
                                business_category = result.get('category')
                            elif tool['name'] == 'assess_profitability':
                                profitability = result

                            tool_result_contents.append({
                                'toolResult': {
                                    'toolUseId': tool['toolUseId'],
                                    'content': [{'json': result}]
                                }
                            })

                    messages.append({'role': 'user', 'content': tool_result_contents})
                else:
                    # Agent finished
                    break

            # Extract final summary text
            summary = ''
            for block in assistant_msg.get('content', []):
                if 'text' in block:
                    summary = block['text']
                    break

            return {
                'success': True,
                'transactions': validated_transactions,
                'analysis': {
                    'business_category': business_category,
                    'profitability': profitability,
                    'summary': summary
                },
                'agent_steps': len([m for m in messages if m['role'] == 'assistant'])
            }

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def parse_receipt_image(self, image_data, image_format='jpeg'):
        """Multimodal: Parse a receipt/handwritten note image using Nova vision."""
        if isinstance(image_data, str):
            image_bytes = base64.b64decode(image_data)
        else:
            image_bytes = image_data

        messages = [
            {
                'role': 'user',
                'content': [
                    {
                        'image': {
                            'format': image_format,
                            'source': {'bytes': image_bytes}
                        }
                    },
                    {
                        'text': '''This is a photo of a handwritten receipt or transaction record from a Kenyan informal trader.
Extract ALL transactions visible. Return ONLY valid JSON array:
[{"type": "purchase"|"sale"|"expense", "item": "name", "quantity": number, "unit_price": number, "total": number, "payment_method": "cash"|"mpesa"|"credit"}]

Handle Swahili, Sheng, or English text. Be precise with numbers.'''
                    }
                ]
            }
        ]

        try:
            response = self.bedrock.converse(
                modelId=MODEL_ID,
                messages=messages,
                inferenceConfig={'temperature': 0.1, 'maxTokens': 2000}
            )

            content = response['output']['message']['content'][0]['text'].strip()
            if content.startswith('```'):
                content = content.split('```')[1]
                if content.startswith('json'):
                    content = content[4:]
            parsed = json.loads(content.strip())
            if not isinstance(parsed, list):
                parsed = [parsed]

            # Run each through the agentic flow for validation
            all_validated = []
            for txn in parsed:
                result = _handle_tool('validate_transaction', txn)
                if result.get('valid'):
                    all_validated.append(result['transaction'])

            return {
                'success': True,
                'transactions': all_validated,
                'source': 'image',
                'raw_extracted': len(parsed),
                'validated': len(all_validated)
            }

        except Exception as e:
            return {'success': False, 'error': str(e)}
