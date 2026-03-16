from datetime import datetime, timedelta
import random

def get_mock_transactions():
    """Generate 3 months of mock transaction history"""
    random.seed(42)
    
    transactions = []
    items = ['tomatoes', 'onions', 'potatoes', 'cabbage', 'spinach', 'carrots']
    
    # Generate transactions for last 90 days
    for i in range(90):
        date = (datetime.now() - timedelta(days=90-i)).strftime('%Y-%m-%d')
        
        # 2-3 transactions per day
        for _ in range(random.randint(2, 3)):
            item = random.choice(items)
            
            # Purchase
            purchase_qty = random.randint(30, 100)
            purchase_price = random.randint(15, 30)
            transactions.append({
                'date': date,
                'type': 'purchase',
                'item': item,
                'quantity': purchase_qty,
                'unit_price': purchase_price,
                'total': purchase_qty * purchase_price,
                'payment_method': 'mpesa',
                'verified': True
            })
            
            # Sale (80-90% of purchase)
            sale_qty = int(purchase_qty * random.uniform(0.8, 0.9))
            sale_price = int(purchase_price * random.uniform(1.5, 2.0))
            transactions.append({
                'date': date,
                'type': 'sale',
                'item': item,
                'quantity': sale_qty,
                'unit_price': sale_price,
                'total': sale_qty * sale_price,
                'payment_method': 'mpesa',
                'verified': True
            })
        
        # Random expense
        if random.random() > 0.7:
            transactions.append({
                'date': date,
                'type': 'expense',
                'item': random.choice(['transport', 'market_fee', 'packaging']),
                'quantity': 1,
                'unit_price': random.randint(50, 200),
                'total': random.randint(50, 200),
                'payment_method': 'cash',
                'verified': False
            })
    
    return transactions

def calculate_credit_score(transactions):
    """Calculate credit score from transactions"""
    
    if not transactions:
        return {'score': 0, 'grade': 'D', 'status': 'No Data'}
    
    # Calculate metrics
    months = len(set(t['date'][:7] for t in transactions))
    
    revenue = sum(t['total'] for t in transactions if t['type'] == 'sale')
    cogs = sum(t['total'] for t in transactions if t['type'] == 'purchase')
    expenses = sum(t['total'] for t in transactions if t['type'] == 'expense')
    
    profit = revenue - cogs - expenses
    margin = (profit / revenue * 100) if revenue > 0 else 0
    
    verified = sum(1 for t in transactions if t.get('verified'))
    verification_rate = verified / len(transactions) if transactions else 0
    
    # Scoring
    score = 0
    
    # Consistency (40 points)
    if months >= 3:
        score += 40
    elif months >= 2:
        score += 25
    else:
        score += 10
    
    # Profitability (30 points)
    if margin > 20:
        score += 30
    elif margin > 10:
        score += 20
    elif margin > 0:
        score += 10
    
    # Verification (20 points)
    score += int(verification_rate * 20)
    
    # Volume (10 points)
    if revenue > 100000:
        score += 10
    elif revenue > 50000:
        score += 5
    
    # Grade
    if score >= 80:
        grade, status = 'A', 'Loan Ready'
    elif score >= 60:
        grade, status = 'B', 'Almost There'
    elif score >= 40:
        grade, status = 'C', 'Building History'
    else:
        grade, status = 'D', 'Keep Recording'
    
    return {
        'score': score,
        'grade': grade,
        'status': status,
        'metrics': {
            'months': months,
            'revenue': revenue,
            'profit': profit,
            'margin': round(margin, 1),
            'verification_rate': round(verification_rate * 100, 1)
        }
    }

def generate_financial_report(transactions):
    """Generate P&L and summary"""
    
    revenue = sum(t['total'] for t in transactions if t['type'] == 'sale')
    cogs = sum(t['total'] for t in transactions if t['type'] == 'purchase')
    expenses = sum(t['total'] for t in transactions if t['type'] == 'expense')
    
    gross_profit = revenue - cogs
    net_profit = gross_profit - expenses
    
    gross_margin = (gross_profit / revenue * 100) if revenue > 0 else 0
    net_margin = (net_profit / revenue * 100) if revenue > 0 else 0
    
    return {
        'revenue': revenue,
        'cogs': cogs,
        'gross_profit': gross_profit,
        'gross_margin': round(gross_margin, 1),
        'expenses': expenses,
        'net_profit': net_profit,
        'net_margin': round(net_margin, 1),
        'period': f"{transactions[0]['date']} to {transactions[-1]['date']}" if transactions else "No data"
    }
