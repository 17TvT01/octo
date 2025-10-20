from database import Database
from mysql.connector import Error
import json


ORDER_STATUSES = (
    "pending",
    "confirmed",
    "sent_to_kitchen",
    "processing",
    "completed",
    "cancelled",
    "served"
)

STATUS_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"sent_to_kitchen", "cancelled"},
    "sent_to_kitchen": {"processing", "cancelled"},
    "processing": {"completed", "cancelled"},
    "completed": {"served"},
    "served": set(),
    "cancelled": set()
}

STATUS_ALIASES = {
    "pending": "pending",
    "cho duyet": "pending",
    "cho xac nhan": "pending",
    "confirmed": "confirmed",
    "da xac nhan": "confirmed",
    "xac nhan": "confirmed",
    "sent_to_kitchen": "sent_to_kitchen",
    "gui bep": "sent_to_kitchen",
    "chua xu ly": "sent_to_kitchen",
    "processing": "processing",
    "dang xu ly": "processing",
    "in_progress": "processing",
    "completed": "completed",
    "hoan thanh": "completed",
    "done": "completed",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "da huy": "cancelled",
    "huy": "cancelled",
    "served": "served",
    "da phuc vu": "served"
}


class OrderManager:
    def __init__(self):
        try:
            self.db = Database()
        except Exception as e:
            print(f"Error initializing OrderManager: {e}")
            raise

    def ensure_connection(self):
        self.db.reconnect_if_needed()

    def _normalize_status(self, status):
        if status is None:
            return None
        normalized = str(status).strip().lower()
        return STATUS_ALIASES.get(normalized, normalized)

    def _is_transition_allowed(self, current_status, new_status):
        if current_status == new_status:
            return True
        allowed = STATUS_TRANSITIONS.get(current_status, set())
        return new_status in allowed

    def _sanitize_bool(self, value):
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            cleaned = value.strip().lower()
            if cleaned in {"1", "true", "yes", "y"}:
                return True
            if cleaned in {"0", "false", "no", "n"}:
                return False
        return bool(value)

    def _validate_items(self, items):
        if not isinstance(items, list) or len(items) == 0:
            raise ValueError("Danh sach san pham phai la list va khong duoc rong")

        sanitized_items = []
        total_price = 0.0

        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Item thu {index} phai la dictionary")

            if "product_id" not in item or "quantity" not in item:
                raise ValueError(f"Item thu {index} phai co product_id va quantity")

            try:
                product_id = int(item["product_id"])
                quantity = int(item["quantity"])
            except (TypeError, ValueError):
                raise ValueError(f"product_id va quantity trong item thu {index} phai la so nguyen")

            if product_id <= 0 or quantity <= 0:
                raise ValueError(f"product_id va quantity trong item thu {index} phai lon hon 0")

            self.db.cursor.execute(
                "SELECT price FROM products WHERE id = %s",
                (product_id,)
            )
            product = self.db.cursor.fetchone()
            if not product:
                raise ValueError(f"San pham voi ID {product_id} khong ton tai")

            price = float(product[0])
            total_price += price * quantity

            selected_options = item.get("selected_options")
            if selected_options is not None:
                try:
                    json.dumps(selected_options)
                except (TypeError, ValueError):
                    raise ValueError(f"selected_options trong item thu {index} khong hop le")

            sanitized_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "selected_options": selected_options
            })

        return sanitized_items, round(total_price, 2)

    def add_order(self, customer_name, items, total_price, status="pending",
                  order_type=None, payment_method=None, table_number=None,
                  needs_assistance=False, note=None, customer_email=None,
                  email_receipt=False, payment_status="unpaid"):
        try:
            self.ensure_connection()

            if not customer_name or not str(customer_name).strip():
                raise ValueError("Ten khach hang khong duoc de trong")

            normalized_status = self._normalize_status(status or "pending") or "pending"
            if normalized_status not in ORDER_STATUSES:
                raise ValueError(f"Trang thai {status} khong hop le")
            if normalized_status == "served":
                raise ValueError("Khong the tao don hang o trang thai served")

            sanitized_items, computed_total = self._validate_items(items)

            total_price_value = computed_total
            if total_price is not None:
                try:
                    provided_total = float(total_price)
                    if abs(provided_total - computed_total) <= 0.01:
                        total_price_value = round(provided_total, 2)
                except (TypeError, ValueError):
                    total_price_value = computed_total

            next_id = self.db.get_next_id(table="orders")
            if next_id is None:
                raise Exception("Khong the tao ID don hang")

            needs_assistance_value = self._sanitize_bool(needs_assistance)
            email_receipt_value = self._sanitize_bool(email_receipt)
            if needs_assistance_value is None:
                needs_assistance_value = False
            if email_receipt_value is None:
                email_receipt_value = False
            payment_status_value = "paid" if str(payment_status).strip().lower() == "paid" else "unpaid"

            sql = '''INSERT INTO orders (id, customer_name, total_price, status,
                     order_type, payment_method, table_number, needs_assistance,
                     note, customer_email, email_receipt, payment_status)
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)'''
            values = (
                next_id,
                str(customer_name).strip(),
                float(total_price_value),
                normalized_status,
                order_type,
                payment_method,
                table_number,
                needs_assistance_value,
                note,
                customer_email,
                email_receipt_value,
                payment_status_value
            )
            self.db.cursor.execute(sql, values)

            item_sql = '''INSERT INTO order_items (order_id, product_id, quantity, selected_options)
                          VALUES (%s, %s, %s, %s)'''
            item_values = []
            for item in sanitized_items:
                selected = item.get("selected_options")
                selected_json = json.dumps(selected) if selected is not None else None
                item_values.append((next_id, item["product_id"], item["quantity"], selected_json))
            self.db.cursor.executemany(item_sql, item_values)

            self.db.conn.commit()
            print(f"Don hang duoc tao thanh cong voi ID: {next_id}")
            return next_id
        except ValueError as e:
            print(f"Loi validation: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None
        except Error as e:
            print(f"Loi database khi them don hang: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None
        except Exception as e:
            print(f"Loi khong xac dinh: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None

    def update_order_details(self, order_id, items=None, note=None,
                             table_number=None, customer_name=None,
                             needs_assistance=None):
        try:
            self.ensure_connection()

            self.db.cursor.execute("SELECT id FROM orders WHERE id = %s", (order_id,))
            if not self.db.cursor.fetchone():
                print(f"Khong tim thay don hang {order_id}")
                return None

            sanitized_items = None
            total_price = None

            if items is not None:
                sanitized_items, total_price = self._validate_items(items)
                self.db.cursor.execute("DELETE FROM order_items WHERE order_id = %s", (order_id,))
                item_sql = '''INSERT INTO order_items (order_id, product_id, quantity, selected_options)
                              VALUES (%s, %s, %s, %s)'''
                item_values = []
                for item in sanitized_items:
                    selected = item.get("selected_options")
                    selected_json = json.dumps(selected) if selected is not None else None
                    item_values.append((order_id, item["product_id"], item["quantity"], selected_json))
                if item_values:
                    self.db.cursor.executemany(item_sql, item_values)

            update_fields = []
            update_values = []

            if total_price is not None:
                update_fields.append("total_price = %s")
                update_values.append(total_price)
            if note is not None:
                update_fields.append("note = %s")
                update_values.append(note)
            if table_number is not None:
                update_fields.append("table_number = %s")
                update_values.append(table_number)
            if customer_name is not None:
                update_fields.append("customer_name = %s")
                update_values.append(str(customer_name).strip())
            if needs_assistance is not None:
                needs_assistance_value = self._sanitize_bool(needs_assistance)
                if needs_assistance_value is None:
                    needs_assistance_value = False
                update_fields.append("needs_assistance = %s")
                update_values.append(needs_assistance_value)

            if update_fields:
                update_sql = "UPDATE orders SET " + ", ".join(update_fields) + " WHERE id = %s"
                update_values.append(order_id)
                self.db.cursor.execute(update_sql, tuple(update_values))

            self.db.conn.commit()
            return {
                "order_id": order_id,
                "total_price": float(total_price) if total_price is not None else None,
                "items": sanitized_items
            }
        except ValueError as e:
            print(f"Loi validation khi cap nhat don hang: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None
        except Error as e:
            print(f"Loi database khi cap nhat don hang: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None

    def update_order_status(self, order_id, status):
        try:
            self.ensure_connection()

            normalized_status = self._normalize_status(status)
            if not normalized_status:
                raise ValueError("Trang thai khong duoc de trong")
            if normalized_status not in ORDER_STATUSES:
                raise ValueError(f"Trang thai {status} khong hop le")

            self.db.cursor.execute("SELECT status FROM orders WHERE id = %s", (order_id,))
            result = self.db.cursor.fetchone()
            if not result:
                print(f"Khong tim thay don hang {order_id}")
                return False

            current_status = self._normalize_status(result[0])
            if current_status == normalized_status:
                return True

            if not self._is_transition_allowed(current_status, normalized_status):
                raise ValueError(f"Khong the chuyen tu {current_status} sang {normalized_status}")

            update_sql = "UPDATE orders SET status = %s"
            params = [normalized_status]
            if normalized_status != "served":
                update_sql += ", qr_code_data = NULL"
            update_sql += " WHERE id = %s"
            params.append(order_id)

            self.db.cursor.execute(update_sql, tuple(params))
            self.db.conn.commit()
            print(f"Order {order_id} status updated to {normalized_status}")
            return True
        except ValueError as e:
            print(f"Loi validation khi cap nhat trang thai: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return False
        except Error as e:
            print(f"Loi database khi cap nhat trang thai: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return False

    def update_payment_status(self, order_id, payment_status):
        try:
            self.ensure_connection()
            normalized = "paid" if str(payment_status).strip().lower() == "paid" else "unpaid"
            self.db.cursor.execute(
                "UPDATE orders SET payment_status = %s WHERE id = %s",
                (normalized, order_id)
            )
            self.db.conn.commit()
            return True
        except Error as e:
            print(f"Loi khi cap nhat trang thai thanh toan: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return False

    def mark_order_served(self, order_id):
        try:
            self.ensure_connection()

            self.db.cursor.execute("SELECT status, total_price FROM orders WHERE id = %s", (order_id,))
            row = self.db.cursor.fetchone()
            if not row:
                print(f"Khong tim thay don hang {order_id}")
                return None

            current_status = self._normalize_status(row[0])
            if not self._is_transition_allowed(current_status, "served"):
                raise ValueError(f"Trang thai hien tai {current_status} khong cho phep danh dau da phuc vu")

            total_price = float(row[1]) if row[1] is not None else 0.0
            qr_payload = json.dumps({
                "order_id": order_id,
                "amount": round(total_price, 2)
            })

            self.db.cursor.execute(
                "UPDATE orders SET status = %s, qr_code_data = %s WHERE id = %s",
                ("served", qr_payload, order_id)
            )
            self.db.conn.commit()
            print(f"Order {order_id} marked as served")
            return qr_payload
        except ValueError as e:
            print(f"Loi validation khi danh dau da phuc vu: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None
        except Error as e:
            print(f"Loi database khi danh dau da phuc vu: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return None

    def get_qr_code_data(self, order_id):
        try:
            self.ensure_connection()
            self.db.cursor.execute("SELECT qr_code_data FROM orders WHERE id = %s", (order_id,))
            row = self.db.cursor.fetchone()
            return row[0] if row else None
        except Error as e:
            print(f"Loi database khi lay du lieu QR: {e}")
            return None

    def get_order(self, order_id):
        try:
            self.ensure_connection()
            sql = '''SELECT * FROM orders WHERE id = %s'''
            self.db.cursor.execute(sql, (order_id,))
            order = self.db.cursor.fetchone()
            if not order:
                return None

            columns = [desc[0] for desc in self.db.cursor.description]
            order_dict = dict(zip(columns, order))

            item_sql = '''SELECT oi.product_id, oi.quantity, oi.selected_options, p.name, p.price FROM order_items oi
                          JOIN products p ON oi.product_id = p.id
                          WHERE oi.order_id = %s'''
            self.db.cursor.execute(item_sql, (order_id,))
            items = self.db.cursor.fetchall()
            item_columns = [desc[0] for desc in self.db.cursor.description]
            order_items = [dict(zip(item_columns, item)) for item in items]

            for item in order_items:
                selected = item.get("selected_options")
                if isinstance(selected, str):
                    try:
                        item["selected_options"] = json.loads(selected)
                    except (TypeError, ValueError):
                        pass

            order_dict["items"] = order_items
            return order_dict
        except Error as e:
            print(f"Error getting order: {e}")
            return None

    def get_all_orders(self, status=None):
        try:
            self.ensure_connection()
            sql = '''SELECT * FROM orders'''
            params = ()

            if status:
                if isinstance(status, (list, tuple, set)):
                    normalized_statuses = []
                    for item in status:
                        normalized = self._normalize_status(item)
                        if normalized and normalized in ORDER_STATUSES:
                            normalized_statuses.append(normalized)
                    if normalized_statuses:
                        placeholders = ", ".join(["%s"] * len(normalized_statuses))
                        sql += f" WHERE status IN ({placeholders})"
                        params = tuple(normalized_statuses)
                else:
                    normalized = self._normalize_status(status)
                    if normalized and normalized in ORDER_STATUSES:
                        sql += " WHERE status = %s"
                        params = (normalized,)

            sql += " ORDER BY id DESC"
            self.db.cursor.execute(sql, params)
            orders = self.db.cursor.fetchall()
            columns = [desc[0] for desc in self.db.cursor.description]
            return [dict(zip(columns, order)) for order in orders]
        except Error as e:
            print(f"Error getting orders: {e}")
            return []

    def get_orders_by_statuses(self, statuses):
        return self.get_all_orders(status=statuses)

    def delete_order(self, order_id):
        try:
            self.ensure_connection()
            self.db.cursor.execute("DELETE FROM order_items WHERE order_id = %s", (order_id,))
            self.db.cursor.execute("DELETE FROM orders WHERE id = %s", (order_id,))
            self.db.conn.commit()
            print(f"Order {order_id} deleted successfully")
            return True
        except Error as e:
            print(f"Error deleting order: {e}")
            if self.db.conn:
                self.db.conn.rollback()
            return False
