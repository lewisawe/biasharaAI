"""Nova Act integration for automated bookkeeping into Wave Accounting."""
import os


def automate_bookkeeping(transaction):
    """Use Nova Act to enter a transaction into Wave Accounting."""
    try:
        from nova_act import NovaAct
    except ImportError:
        return simulate_bookkeeping(transaction)

    nova_act_api_key = os.getenv('NOVA_ACT_API_KEY')
    if not nova_act_api_key:
        return simulate_bookkeeping(transaction)

    txn_type = transaction.get('type', 'expense')
    item = transaction.get('item', 'Unknown')
    quantity = transaction.get('quantity', 0)
    total = transaction.get('total', 0)
    date = transaction.get('date', '')
    payment = transaction.get('payment_method', 'cash')
    description = f"{txn_type.title()}: {item} x{quantity}"
    payment_display = 'M-Pesa' if payment == 'mpesa' else payment.title()

    try:
        with NovaAct(
            starting_page="https://my.waveapps.com/login",
            nova_act_api_key=nova_act_api_key,
            headless=True
        ) as nova:
            nova.act("Click on the email input field")
            nova.page.keyboard.type(os.getenv('WAVE_EMAIL', ''))
            nova.act("Click on the password field")
            nova.page.keyboard.type(os.getenv('WAVE_PASSWORD', ''))
            nova.act("Click the sign in button and wait for the dashboard to load")

            if txn_type == 'sale':
                nova.act("Navigate to the Transactions page")
                nova.act("Click 'Add Income' button")
                nova.act(f"Fill in the description field with: {description}")
                nova.act(f"Set the date to {date}")
                nova.act(f"Set the amount to {total}")
                nova.act(f"Select the payment account or method closest to {payment_display}")
                nova.act("Select 'Sales' as the category")
                nova.act("Click Save to record the income")
            else:
                nova.act("Navigate to the Transactions page")
                nova.act("Click 'Add Expense' button")
                nova.act(f"Fill in the description field with: {description}")
                nova.act(f"Set the date to {date}")
                nova.act(f"Set the amount to {total}")
                nova.act(f"Select the payment account or method closest to {payment_display}")
                category = 'Cost of Goods Sold' if txn_type == 'purchase' else 'Operating Expenses'
                nova.act(f"Select '{category}' as the category")
                nova.act("Click Save to record the expense")

            confirmation = nova.act_get(
                "Check if a success message appeared. Return 'yes' or 'no'."
            )

        return {
            'success': True,
            'entry_description': description,
            'confirmed': 'yes' in (confirmation.response or '').lower()
        }

    except Exception as e:
        return {'success': False, 'error': str(e)}


def simulate_bookkeeping(transaction):
    """Simulated version for demo when Nova Act is not available."""
    return {
        'success': True,
        'simulated': True,
        'entry_description': f"{transaction.get('type', 'expense').title()}: {transaction.get('item', 'Unknown')} x{transaction.get('quantity', 0)}",
        'platform': 'Wave Accounting',
        'status': 'Would be entered via Nova Act UI automation'
    }
