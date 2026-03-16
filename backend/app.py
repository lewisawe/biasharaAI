from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
import base64
from nova_parser import NovaParser
from nova_act_bookkeeper import automate_bookkeeping, simulate_bookkeeping
from mock_data import get_mock_transactions, calculate_credit_score, generate_financial_report

app = Flask(__name__)
CORS(app)

parser = NovaParser()
transactions = get_mock_transactions()


@app.route('/api/parse', methods=['POST'])
def parse_transaction():
    """Agentic: Parse transaction text using Nova with multi-step tool use."""
    data = request.json
    text = data.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided'}), 400

    result = parser.parse_transaction(text)
    if result['success']:
        for txn in result['transactions']:
            txn['date'] = datetime.now().strftime('%Y-%m-%d')
            txn['verified'] = True
            transactions.append(txn)
        return jsonify(result)
    return jsonify(result), 500


@app.route('/api/parse-image', methods=['POST'])
def parse_receipt_image():
    """Multimodal: Parse a receipt image using Nova vision."""
    if 'image' not in request.files and 'image_data' not in (request.json or {}):
        return jsonify({'error': 'No image provided'}), 400

    if 'image' in request.files:
        file = request.files['image']
        image_data = file.read()
        ext = file.filename.rsplit('.', 1)[-1].lower() if file.filename else 'jpeg'
        fmt = {'jpg': 'jpeg', 'jpeg': 'jpeg', 'png': 'png', 'webp': 'webp'}.get(ext, 'jpeg')
    else:
        b64 = request.json['image_data']
        if ',' in b64:
            b64 = b64.split(',')[1]
        image_data = base64.b64decode(b64)
        fmt = request.json.get('format', 'jpeg')

    result = parser.parse_receipt_image(image_data, fmt)
    if result['success']:
        for txn in result['transactions']:
            txn['date'] = datetime.now().strftime('%Y-%m-%d')
            txn['verified'] = False
            txn['source'] = 'image'
            transactions.append(txn)
        return jsonify(result)
    return jsonify(result), 500


@app.route('/api/bookkeep', methods=['POST'])
def bookkeep_transaction():
    """Nova Act: Automate entry into Wave Accounting."""
    data = request.json
    txn = data.get('transaction')
    if not txn:
        return jsonify({'error': 'No transaction provided'}), 400

    import os
    if os.getenv('NOVA_ACT_API_KEY'):
        result = automate_bookkeeping(txn)
    else:
        result = simulate_bookkeeping(txn)
    return jsonify(result)


@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    return jsonify(transactions[-50:])


@app.route('/api/credit-score', methods=['GET'])
def get_credit_score():
    return jsonify(calculate_credit_score(transactions))


@app.route('/api/report', methods=['GET'])
def get_report():
    return jsonify(generate_financial_report(transactions))


@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    return jsonify({
        'transactions': transactions[-20:],
        'credit_score': calculate_credit_score(transactions),
        'report': generate_financial_report(transactions)
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
