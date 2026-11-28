"""Native local calculator. Offline estimates plus explicit private balance lookup."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, simpledialog
from deepseek_account import estimate, get_balance, AccountError, PRICING_AS_OF, PRICING_SOURCE

def main():
    root = tk.Tk()
    root.title("AI Infrastructure Cost Calculator — DeepSeek")
    root.geometry("680x510")
    root.minsize(550, 440)
    frame = ttk.Frame(root, padding=20)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)
    ttk.Label(frame, text="DeepSeek cost estimator", font=("Sans", 18, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
    model = tk.StringVar(value="deepseek-flash")
    period = tk.StringVar(value="peak")
    for row, title, variable, values in (
        (1, "Model", model, ("deepseek-flash", "deepseek-v4-pro")),
        (2, "Rate period", period, ("peak", "off-peak")),
    ):
        ttk.Label(frame, text=title).grid(row=row, column=0, sticky="w", pady=5)
        ttk.Combobox(frame, textvariable=variable, values=values, state="readonly").grid(row=row, column=1, sticky="ew")
    inputs = []
    for row, title, default in ((3, "Cached input tokens", "0"), (4, "Uncached input tokens", "1000000"), (5, "Output tokens", "200000")):
        ttk.Label(frame, text=title).grid(row=row, column=0, sticky="w", pady=5)
        value = tk.StringVar(value=default)
        ttk.Entry(frame, textvariable=value).grid(row=row, column=1, sticky="ew")
        inputs.append(value)
    result = tk.StringVar()
    def calculate(*_):
        try:
            total = estimate(model.get(), period.get(), *(int(v.get()) for v in inputs))
            result.set(f"Estimated token cost: USD {total:,.6f}")
        except ValueError:
            result.set("Enter nonnegative whole token counts.")
    for v in [model, period, *inputs]:
        v.trace_add("write", calculate)
    ttk.Label(frame, textvariable=result, font=("Sans", 15, "bold")).grid(row=6, column=0, columnspan=2, sticky="w", pady=12)
    ttk.Label(frame, text=f"Rate snapshot: {PRICING_AS_OF}. Estimates only; excludes taxes, extra tools and other fees.", wraplength=590).grid(row=7, column=0, columnspan=2, sticky="w")
    ttk.Label(frame, text=PRICING_SOURCE, wraplength=590).grid(row=8, column=0, columnspan=2, sticky="w")
    ttk.Separator(frame).grid(row=9, column=0, columnspan=2, sticky="ew", pady=14)
    balance = tk.StringVar(value="No account connected. Key is never saved.")
    messages = queue.Queue()
    def lookup():
        key = simpledialog.askstring("DeepSeek API key", "Enter your key for a one-time balance lookup:", show="*", parent=root)
        if not key:
            return
        button.configure(state="disabled")
        balance.set("Retrieving account balance…")
        def work():
            try:
                data = get_balance(key.strip())
                text = "; ".join(x["currency"] + " " + x["total_balance"] for x in data["balance_infos"])
                messages.put(("Available: " if data["is_available"] else "Provider marks balance unavailable: ") + (text or "No balances returned"))
            except AccountError as exc:
                messages.put(str(exc))
            except Exception:
                messages.put("Balance lookup failed.")
        threading.Thread(target=work, daemon=True).start()
    button = ttk.Button(frame, text="Check DeepSeek balance", command=lookup)
    button.grid(row=10, column=0, columnspan=2, sticky="w")
    ttk.Label(frame, textvariable=balance, wraplength=590).grid(row=11, column=0, columnspan=2, sticky="w", pady=8)
    def poll():
        try:
            balance.set(messages.get_nowait())
            button.configure(state="normal")
        except queue.Empty:
            pass
        root.after(100, poll)
    calculate()
    root.after(100, poll)
    root.mainloop()

if __name__ == "__main__":
    main()
