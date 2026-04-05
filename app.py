from flask import Flask, request, jsonify
from datetime import datetime, timedelta

app = Flask(__name__)

# Хранилище транзакций
transactions = []
next_id = 1


def check_fraud(from_acc, to_acc, amount):
    # 1. Перевод самому себе
    if from_acc == to_acc:
        return "BLOCKED", 100, "Нельзя переводить самому себе"

    # 2. Сумма больше 100 000
    if amount > 100000:
        return "BLOCKED", 95, f"Сумма {amount} превышает лимит 100 000"

    # 3. Подозрительная сумма 99 999
    if amount == 99999:
        return "REVIEW", 70, "Подозрительная сумма 99 999"

    # 4. Слишком много переводов за 5 минут
    five_min_ago = datetime.now() - timedelta(minutes=5)
    count = 0
    for t in transactions:
        t_time = datetime.strptime(t["created_at"], "%Y-%m-%d %H:%M:%S")
        if t["from_account"] == from_acc and t_time >= five_min_ago:
            count += 1

    if count >= 5:
        return "BLOCKED", 90, f"Слишком много переводов ({count + 1} за 5 минут)"

    # 5. Ночной перевод
    if datetime.now().hour < 5:
        return "REVIEW", 50, "Перевод в ночное время"

    # 6. Круглая сумма
    if amount == int(amount):
        return "APPROVED", 10, "Круглая сумма"

    # Всё хорошо
    return "APPROVED", 0, None


@app.route('/api/transactions', methods=['POST'])
def create():
    global next_id

    data = request.get_json()

    if not data:
        return jsonify({"error": "Нет данных"}), 400

    if "from_account" not in data or "to_account" not in data or "amount" not in data:
        return jsonify({"error": "Не хватает полей"}), 400

    from_acc = data["from_account"]
    to_acc = data["to_account"]
    amount = data["amount"]

    if amount <= 0:
        return jsonify({"error": "Сумма должна быть больше 0"}), 400

    status, risk, reason = check_fraud(from_acc, to_acc, amount)

    transaction = {
        "id": next_id,
        "from_account": from_acc,
        "to_account": to_acc,
        "amount": amount,
        "status": status,
        "risk_score": risk,
        "reason": reason,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    transactions.append(transaction)
    next_id += 1

    response = {
        "id": transaction["id"],
        "status": status,
        "risk_score": risk,
        "reason": reason
    }

    if status == "BLOCKED":
        return jsonify(response), 403
    return jsonify(response), 200


@app.route('/api/transactions', methods=['GET'])
def get_all():
    return jsonify(transactions)


@app.route('/api/transactions/<int:tid>', methods=['GET'])
def get_one(tid):
    for t in transactions:
        if t["id"] == tid:
            return jsonify(t)
    return jsonify({"error": "Не найдено"}), 404


@app.route('/api/statistics', methods=['GET'])
def stats():
    total = len(transactions)
    approved = sum(1 for t in transactions if t["status"] == "APPROVED")
    blocked = sum(1 for t in transactions if t["status"] == "BLOCKED")
    review = sum(1 for t in transactions if t["status"] == "REVIEW")

    return jsonify({
        "total": total,
        "approved": approved,
        "blocked": blocked,
        "review": review
    })


if __name__ == '__main__':
    print("=" * 50)
    print("FraudGuard сервер запущен")
    print("=" * 50)
    print("Адрес: http://localhost:5000")
    print()
    print("Доступные API:")
    print("  POST   /api/transactions       - создать транзакцию")
    print("  GET    /api/transactions       - все транзакции")
    print("  GET    /api/transactions/1     - транзакция по ID")
    print("  GET    /api/statistics         - статистика")
    print("=" * 50)
    print("Нажми Ctrl+C для остановки")
    print()

    app.run(debug=True, port=5000)