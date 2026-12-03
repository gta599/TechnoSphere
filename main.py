import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from db import get_connection
from PIL import Image, ImageTk
from pathlib import Path
from tkinter import simpledialog
from decimal import Decimal
from datetime import date
from mysql.connector import Error

def show_catalog(user):

    cart = {}

    def show_orders():
        orders_window = tk.Toplevel(root)
        orders_window.title("ТехноСфера - Управление заказами")
        orders_window.geometry("900x500")

        orders_window.transient(root)
        orders_window.grab_set()

        orders_tree = ttk.Treeview(
            orders_window,
            columns=("id", "date", "client", "total"),
            show="headings",
            selectmode="browse"
        )
        orders_tree.heading("id", text="Номер заказа")
        orders_tree.heading("date", text="Дата заказа")
        orders_tree.heading("client", text="ФИО клиента")
        orders_tree.heading("total", text="Итоговая стоимость")

        orders_tree.column("id", width=100)
        orders_tree.column("date", width=120)
        orders_tree.column("client", width=300)
        orders_tree.column("total", width=170)
        orders_tree.pack(fill='both', expand=True, padx=10, pady=10)

        tk.Label(orders_window, text="Состав заказа", font=("Arial", 12, "bold")).pack(pady=5)
        items_tree = ttk.Treeview(
            orders_window,
            columns=("id", "name", "modification", "price", "quantity", "total"),
            show='headings',
            selectmode="browse",
            height=6
        )
        items_tree.heading("id", text="ID")
        items_tree.heading("name", text="Название")
        items_tree.heading("modification", text="Модификация")
        items_tree.heading("price", text="Цена")
        items_tree.heading("quantity", text="Количество")
        items_tree.heading("total", text="Стоимость")

        items_tree.column("id", width=40)
        items_tree.column("name", width=200)
        items_tree.column("modification", width=150)
        items_tree.column("price", width=100)
        items_tree.column("quantity", width=100)
        items_tree.column("total", width=130)

        items_tree.pack(fill="both", expand=True, padx=10, pady=10)
        orders_window.geometry("900x650")

        def delete_order():
            selected=orders_tree.selection()

            if not selected:
                messagebox.showwarning("Внимание","Выберите заказ")
                return
            values = orders_tree.item(selected[0], 'values')
            order_id = int(values[0])

            if not messagebox.askyesno("Подтверждение", f"Удалить заказ №{order_id}?", parent=orders_window):
                return

            connection = None
            cursor = None
            try:
                connection = get_connection()
                cursor = connection.cursor(dictionary=True)

                connection.start_transaction()
                cursor.execute("select id from orders where id = %s for update", (order_id,))
                if cursor.fetchone() is None:
                    raise ValueError("Заказ не найден")
                cursor.execute("select product_item_id, quantity from order_items where order_id = %s for update", (order_id,))
                items = cursor.fetchall()
                for item in items:
                    cursor.execute("update product_items set quantity = quantity + %s where id = %s", (item['quantity'], item['product_item_id']))
                cursor.execute('delete from orders where id = %s', (order_id,))
                connection.commit()
            except(Error, ValueError) as e:
                if connection is not None:
                    connection.rollback()
                messagebox.showerror("Ошибка", str(e))
                return
            finally:
                if cursor is not None:
                    cursor.close()
                if connection is not None:
                    connection.close()
            messagebox.showinfo("Успешно", "Заказ удален")
            load_orders()
            for item in items_tree.get_children():
                items_tree.delete(item)

            apply_filters()




        def load_order_items(event):
            selected=orders_tree.selection()

            for item in items_tree.get_children():
                items_tree.delete(item)

            if not selected:
                return
            values = orders_tree.item(selected[0], 'values')
            order_id = int(values[0])

            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            query = """
            select order_items.id, products.name, modifications.value as modification, order_items.unit_price, order_items.quantity, order_items.unit_price * order_items.quantity as total
            from order_items
            join product_items on order_items.product_item_id = product_items.id
            join products on product_items.product_id = products.id 
            join modifications on product_items.modification_id = modifications.id
            where order_items.order_id = %s
            """

            cursor.execute(query, (order_id,))
            items = cursor.fetchall()

            cursor.close()
            connection.close()

            for item in items:
                items_tree.insert('', 'end', values=(item["id"], item["name"], item["modification"], item["unit_price"], item["quantity"], item["total"]))

        def delete_order_item():
            selected = items_tree.selection()

            if not selected:
                messagebox.showwarning("Внимание", "Выберите товар")
                return

            values = items_tree.item(selected[0], 'values')
            item_id = int(values[0])

            if not messagebox.askyesno('Подтверждение', "Удалить выбранную позицию?", parent=orders_window):
                return
            connection = None
            cursor = None
            try:
                connection = get_connection()
                cursor = connection.cursor(dictionary=True)

                connection.start_transaction()

                cursor.execute("""
                select product_item_id, quantity
                from order_items
                where id = %s
                for update
                """, (item_id,))
                item = cursor.fetchone()

                if item is None:
                    raise ValueError("Позиция не найдена")
                cursor.execute("update product_items set quantity = quantity + %s where id = %s",
                           (item['quantity'], item['product_item_id']))
                cursor.execute('delete from order_items where id = %s', (item_id,))

                connection.commit()
            except(Error, ValueError) as e:
                if connection is not None:
                    connection.rollback()

                messagebox.showerror("Ошибка", str(e))
                return
            finally:
                if cursor is not None:
                    cursor.close()
                if connection is not None:
                    connection.close()
            load_orders()
            for item in items_tree.get_children():
                items_tree.delete(item)
            apply_filters()

            messagebox.showinfo("Успешно", "Позиция удадена")




        def edit_order_date():
            selected = orders_tree.selection()

            if not selected:
                messagebox.showwarning("Внимание", "Выберите заказ")
                return

            values = orders_tree.item(selected[0], "values")
            order_id = int(values[0])
            old_date = values[1]

            new_date = simpledialog.askstring("Изменение даты", "Выберите дату (ГГГГ-ММ-ДД):", initialvalue=old_date, parent=orders_window)
            if new_date is None:
                return
            try:
                new_date = date.fromisoformat(new_date)
            except ValueError:
                messagebox.showerror("Ошибка", "Некоррекиная дата")
                return

            connection = get_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("update orders set order_date = %s where id = %s", (new_date, order_id))
            connection.commit()

            cursor.close()
            connection.close()

            load_orders()

            messagebox.showinfo("Успешно", "Дата заказа изменена")


        def load_orders():
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            query = """
            select orders.id, orders.order_date, concat_ws(' ', users.surname, users.name, users.middlename) as client, coalesce(sum(order_items.quantity * order_items.unit_price), 0) as total
            FROM orders
            JOIN users ON orders.user_id = users.id
            LEFT JOIN order_items ON orders.id = order_items.order_id
            group by orders.id, orders.order_date, users.surname, users.name, users.middlename
            order by orders.id DESC
            """

            cursor.execute(query)

            orders = cursor.fetchall()
            cursor.close()
            connection.close()

            for item in orders_tree.get_children():
                orders_tree.delete(item)
            for order in orders:
                orders_tree.insert('', 'end', values=(order['id'], order['order_date'],order['client'],order['total']))

        buttons_frame = tk.Frame(orders_window)
        buttons_frame.pack(pady=10)
        tk.Button(buttons_frame, text ="Удалить заказ", command=delete_order).pack(side="left",padx=5)

        if user["role"] == "admin":
            tk.Button(buttons_frame, text="Изменить дату", command=edit_order_date).pack(side='left', padx=5)

            tk.Button(buttons_frame, text="Удалить позицию", command=delete_order_item).pack(side='left', padx=5)

        orders_tree.bind("<<TreeviewSelect>>", load_order_items)
        load_orders()

    def apply_filters():
        load_products(
            search_entry.get(),
            category_box.get(),
            sort_box.get()
        )

    def show_cart():

        def create_order():
            if not cart:
                messagebox.showwarning("Внимание", "Корзина пуста")
                return
            if not messagebox.askyesno("Подтверждение", "Оформить заказ?", parent=cart_window):
                return

            client_id = user["id"]
            if user["role"] in ["admin", "manager"]:
                client_login = simpledialog.askstring("Клиент", "Введите логин клиента:", parent=cart_window)
                if not client_login:
                    return


            connection = None
            cursor = None

            try:
                connection = get_connection()
                cursor = connection.cursor(dictionary=True)

                connection.start_transaction()

                if user["role"] in ['admin', 'manager']:
                    cursor.execute("""
                    select users.id
                    from users
                    join roles on users.role_id = roles.id
                    where users.login = %s
                    and roles.name = 'client'
                    """, (client_login,))
                    client = cursor.fetchone()
                    if client is None:
                        raise ValueError("Клиент не найден")
                    client_id = client["id"]

                cursor.execute(
                    "insert into orders (order_date, user_id) values (curdate(), %s)", (client_id,))
                order_id = cursor.lastrowid

                for product_id, product in cart.items():

                    cursor.execute("""
                    select product_items.quantity, products.price
                    from product_items
                    join products on product_items.product_id = products.id 
                    where product_items.id = %s
                    for update
                    """, (product_id,))

                    db_product = cursor.fetchone()

                    if db_product is None:
                        raise ValueError("Товар не найден")
                    if product["quantity"] > db_product["quantity"]:
                        raise ValueError(f"Недостаточно товара: {product['name']}")
                    if product['price'] != db_product['price']:
                        raise ValueError("Цена изменилась. Добавьте товар заново")
                    if product["quantity"] <= 0:
                        raise ValueError("Некорректное количество товара")

                    cursor.execute("""
                    insert into order_items
                    (order_id, product_item_id, quantity, unit_price)
                    values (%s, %s, %s, %s)
                    """, (order_id, product_id, product['quantity'], db_product["price"]))

                    cursor.execute("""
                    update product_items
                    set quantity = quantity - %s
                    where id = %s
                    """, (product["quantity"], product_id))

                connection.commit()

            except (Error, ValueError) as e:
                if connection is not None:
                    connection.rollback()

                messagebox.showwarning("Ошибка", str(e))
                return
            finally:
                if cursor is not None:
                    cursor.close()
                if connection is not None:
                    connection.close()

            cart.clear()
            messagebox.showinfo("Успешно", f"Заказ №{order_id} оформлен!")

            cart_window.destroy()
            apply_filters()




        def change_quantity():
            selected = cart_tree.selection()

            if not selected:
                messagebox.showwarning("Внимание", "Выьерите товар")
                return
            values = cart_tree.item(selected[0], 'values')
            product_id = int(values[0])

            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute('select quantity from product_items where id = %s', (product_id,))

            product = cursor.fetchone()

            cursor.close()
            connection.close()

            if product is None or product["quantity"] <= 0:
                messagebox.showwarning("Внимание", "Товар недоступен")
                return

            quantity = simpledialog.askinteger(
                "Количество",
                "Введите новое количество",
                initialvalue=cart[product_id]["quantity"],
                minvalue=1,
                maxvalue=product["quantity"],
                parent=cart_window
                )

            if quantity is None:
                return

            cart[product_id]["quantity"] = quantity

            refresh_cart()

        def remove_from_cart():
            selected = cart_tree.selection()

            if not selected:
                messagebox.showwarning("Внимание", "Выьерите товар")
                return

            values = cart_tree.item(selected[0], "values")
            product_id = int(values[0])

            del cart[product_id]


            refresh_cart()

        def refresh_cart():
            for item in cart_tree.get_children():
                cart_tree.delete(item)
            total = Decimal("0.00")

            for product_id, product in cart.items():
                subtotal = product["price"] * product["quantity"]

                cart_tree.insert("", "end", values=(
                    product_id,
                    product["name"],
                    product["modification"],
                    product["price"],
                    product["quantity"],
                    subtotal

                ))
                total += subtotal
            total_label.config(text=f"Итого: {total:.2f} руб.")


        cart_window = tk.Toplevel(root)
        cart_window.title("ТехноСфера - Корзина")
        cart_window.geometry("800x450")

        cart_window.transient(root)
        cart_window.grab_set()

        cart_tree = ttk.Treeview(
            cart_window,
            columns=("id", "name", "modification", "price", "quantity", "total"),
            show="headings",
            selectmode="browse"
        )
        cart_tree.heading("id", text="ID")
        cart_tree.heading("name", text="Название")
        cart_tree.heading("modification", text="Модификация")
        cart_tree.heading("price", text="Цена")
        cart_tree.heading("quantity", text="Количество")
        cart_tree.heading("total", text="Стоимость")

        cart_tree.column("id", width=40)
        cart_tree.column("name", width=170)
        cart_tree.column("modification", width=120)
        cart_tree.column("price",width=100)
        cart_tree.column("quantity", width=100)
        cart_tree.column("total", width=120)
        cart_tree.pack(fill='both', expand=True, padx=10, pady=10)

        total_label = tk.Label(
            cart_window,
            text="Итого: 0 руб.",
            font=("Arial", 14, "bold")
        )
        total_label.pack(pady=10)

        button_frame = tk.Frame(cart_window)
        button_frame.pack(pady=10)

        tk.Button(button_frame, text="Изменить количество", command=change_quantity).pack(side='left', padx=5)
        tk.Button(button_frame, text="Удалить товар", command=remove_from_cart).pack(side='left', padx=5)
        if user['role'] in ["client", "admin", "manager"]:
            tk.Button(button_frame, text="Оформить заказ", command=create_order).pack(side='left', padx=5)
        tk.Button(button_frame, text="Закрыть корзину", command=cart_window.destroy).pack(side='left', padx=5)




        refresh_cart()

    def add_to_cart():
        selected = tree.selection()

        if not selected:
            messagebox.showwarning("Внимание", "Выберите товар")
            return
        values = tree.item(selected[0], "values")
        product_item_id = int(values[0])
        name = values[1]
        modification = values[3]
        price = Decimal(str(values[4]))
        stock = int(values[5])

        alredy_added = 0
        if product_item_id in cart:
            alredy_added = cart[product_item_id]["quantity"]
        available = stock - alredy_added
        if available <= 0:
            messagebox.showwarning("Внимание", "Недостаточно товара")
            return
        quantity = simpledialog.askinteger(
            "Количество",
            "Сколько товаров добавить?",
            minvalue=1,
            maxvalue=available
        )

        if quantity is None:
            return

        if product_item_id in cart:
            cart[product_item_id]["quantity"] += quantity
        else:
            cart[product_item_id] = {
                "name": name,
                "modification": modification,
                "price": price,
                "quantity": quantity
            }
        messagebox.showinfo("Успешно", "Товар добавлен в корзину")

        print(cart)

    def select_product(event):
        selected = tree.selection()
        if not selected:
            return
        values = tree.item(selected[0], 'values')
        product_item_id = int(values[0])
        info_lable.config(text=f"{values[1]}\nМодификация: {values[3]}\nЦена: {values[4]}\nВ наличии: {values[5]}")

        query = f"""
        select products.image
        from product_items
        join products on product_items.product_id = products.id
        where product_items.id = %s
        """
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, (product_item_id,))
        product = cursor.fetchone()

        cursor.close()
        connection.close()


        path = Path(__file__).resolve().parent / product["image"]
        image = Image.open(path)
        image.thumbnail((180, 180))

        photo = ImageTk.PhotoImage(image)
        image_lable.config(image=photo)
        image_lable.image = photo

    for widget in root.winfo_children():
        widget.destroy()

    root.title("ТехноСфера - Каталог")
    root.geometry("1000x600")

    tk.Label(root, text="Каталог товаров").pack()

    if user is None:
        tk.Label(root, text="Вы вошли как гость").pack()
    else:
        tk.Label(root, text=f"Пользователь: {user['name']}").pack()
        tk.Label(root, text=f"Роль: {user['role']}").pack()
    if user is not None:
        filter_frame = tk.Frame(root)
        filter_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(filter_frame, text="Поиск:").pack(side="left")

        search_entry = tk.Entry(filter_frame)
        search_entry.pack(side='left', padx=5)

        tk.Label(filter_frame, text="Категория:").pack(side="left")

        category_box = ttk.Combobox(
            filter_frame,
            values=["Все категории", "Ноутбуки", "Мыши", "Видеокарты", "Диски", "ОЗУ"],
            state="readonly"
        )
        category_box.current(0)
        category_box.pack(side="left", padx=5)

        tk.Label(filter_frame, text="Сортировка:").pack(side='left')

        sort_box = ttk.Combobox(filter_frame, values=["Без сортировки", "Сначала дешевле", "Сначала дороже"], state="readonly")
        sort_box.current(0)
        sort_box.pack(side="left", padx=5)

        search_button = tk.Button(filter_frame, text="Применить", command=apply_filters)
        search_button.pack(side='left', padx=5)



    tree = ttk.Treeview(
            root,
            columns=("id", "name", "category", "modification", "price", "quantity"),
            show="headings",
            selectmode="browse"
        )
    tree.heading("id", text="ID")
    tree.heading("name", text="Название")
    tree.heading("category", text="Категория")
    tree.heading("modification", text="Модификация")
    tree.heading("price", text="Цена")
    tree.heading("quantity", text="Остаток")

    tree.column("id", width=50)
    tree.column("quantity", width=50)

    tree.bind("<<TreeviewSelect>>", select_product)


    tree.pack(fill='both', expand=True, padx=10, pady=10)

    info_frame = tk.Frame(root)
    info_frame.pack(fill='x', padx=10, pady=10)

    image_lable = tk.Label(info_frame)
    image_lable.pack(side='left', padx=10)

    info_lable = tk.Label(info_frame, text="Выберите товар", justify='left', font=("Arial", 12))
    info_lable.pack(side='left', padx=15)

    if user is not None:
        tk.Button(
            info_frame,
            text="Добавить в корцизу",
            command=add_to_cart
        ).pack(side="left", padx=15)
        tk.Button(info_frame, text="Открыть корзину", command=show_cart).pack(side="right", padx=10)

        if user is not None and user['role'] in ['admin', 'manager']:
            tk.Button(
                info_frame,
                text="Управление заказами",
                command=show_orders
            ).pack(side='right',padx=5)


    def load_products(search="", category="Все категории", sort="Без сортировки"):
        query="""
        select product_items.id, products.name, products.category, modifications.value as modification, products.price, product_items.quantity
        from product_items
        join products on product_items.product_id = products.id
        join modifications on product_items.modification_id = modifications.id
        where products.name like %s
        """
        params = [f"%{search}%"]
        if category != "Все категории":
            query += " and products.category = %s"
            params.append(category)
        if sort == "Сначала дешевле":
            query += " order by products.price ASC"
        elif sort == "Сначала дороже":
            query += " order by products.price DESC"
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)
        tree_list = cursor.fetchall()

        for item in tree.get_children():
            tree.delete(item)
        info_lable.config(text="Выберите товар")
        image_lable.config(image='')
        image_lable.image = None
        for product in tree_list:
            tree.insert("", 'end', values=(product["id"], product["name"], product["category"], product["modification"], product["price"], product["quantity"]))
        cursor.close()
        connection.close()
    load_products()





def authorization():
    login = entry_login.get()
    print(login)
    if login == '':
        messagebox.showwarning("Внимание", "Введите логин!")
    else:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
    select users.id, users.name, roles.name as role
    from users
    join roles on users.role_id = roles.id
    where login = %s
    """
        cursor.execute(query, (login,))
        user = cursor.fetchone()
        cursor.close()
        connection.close()

        if user is None:
            messagebox.showerror("Ошибка", "Пользователь не найден")
        else:
            messagebox.showinfo("Успешно", f"Добро пожаловать, {user['name']} - {user['role']}")
            show_catalog(user)

def guest():
    messagebox.showinfo("Добро пожаловать", "Вы вошли как гость")
    show_catalog(None)





root = tk.Tk()
root.geometry("400x300")
root.title("ТехноСфера - Авторизация")
lable_welcome = tk.Label(root, text='Добро пожаловать а ТехноСферу')
lable_welcome.pack()
lable_login = tk.Label(root, text="Введите логин:")
lable_login.pack()
entry_login = tk.Entry(root)
entry_login.pack()
button_auth= tk.Button(root, text="Войти", command=authorization)
button_auth.pack()
button_guest= tk.Button(root, text="Войти как гость", command=guest)
button_guest.pack()
root.mainloop()
