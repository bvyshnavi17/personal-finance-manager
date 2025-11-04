# notifications.py
import smtplib
import ssl
from db import get_connection

# notifications.py (append this)
from email.message import EmailMessage
import os

def set_notification_settings(user_id):
    """Interactive: set or update email & SMTP settings for this user."""
    print("\n=== Notification Settings ===")
    email = input("Recipient email (where alerts will be sent) (leave blank to disable): ").strip() or None
    if not email:
        # delete any existing row
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM notifications WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()
        print("Notifications disabled for this account.")
        return

    smtp_host = input("SMTP host (e.g., smtp.gmail.com): ").strip()
    smtp_port_raw = input("SMTP port (e.g., 587): ").strip()
    try:
        smtp_port = int(smtp_port_raw)
    except:
        print("⚠ Invalid port. Using 587.")
        smtp_port = 587
    smtp_user = input("SMTP username (email): ").strip()
    smtp_pass = input("SMTP password (app password recommended): ").strip()
    use_tls = input("Use TLS? (Y/n): ").strip().lower() != 'n'

    conn = get_connection()
    cur = conn.cursor()
    # Upsert: if exists update else insert
    cur.execute("SELECT id FROM notifications WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if row:
        cur.execute("""
            UPDATE notifications
            SET email = ?, smtp_host = ?, smtp_port = ?, smtp_user = ?, smtp_pass = ?, use_tls = ?
            WHERE user_id = ?
        """, (email, smtp_host, smtp_port, smtp_user, smtp_pass, 1 if use_tls else 0, user_id))
    else:
        cur.execute("""
            INSERT INTO notifications (user_id, email, smtp_host, smtp_port, smtp_user, smtp_pass, use_tls)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, email, smtp_host, smtp_port, smtp_user, smtp_pass, 1 if use_tls else 0))
    conn.commit()
    conn.close()
    print("✅ Notification settings saved. Test alerts will be sent when budgets near/ exceed limits.")

def get_notification_settings(user_id):
    """Return dict of settings or None if not set."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT email, smtp_host, smtp_port, smtp_user, smtp_pass, use_tls FROM notifications WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    email, smtp_host, smtp_port, smtp_user, smtp_pass, use_tls = row
    return {
        "email": email,
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "smtp_user": smtp_user,
        "smtp_pass": smtp_pass,
        "use_tls": bool(use_tls)
    }

def send_email_notification(user_id, subject, body):
    """Sends an email using the stored settings for user_id. Returns True/False."""
    settings = get_notification_settings(user_id)
    if not settings or not settings.get("email"):
        # nothing set up
        return False, "No notification settings configured."
    to_addr = settings["email"]
    host = settings["smtp_host"]
    port = int(settings["smtp_port"])
    user = settings["smtp_user"]
    password = settings["smtp_pass"]
    use_tls = settings["use_tls"]

    # Build a simple message (RFC 822 style)
    message = f"From: {user}\r\nTo: {to_addr}\r\nSubject: {subject}\r\n\r\n{body}"

    try:
        if use_tls:
            context = ssl.create_default_context()
            with smtplib.SMTP(host, port, timeout=20) as server:
                server.starttls(context=context)
                server.login(user, password)
                server.sendmail(user, [to_addr], message)
        else:
            with smtplib.SMTP(host, port, timeout=20) as server:
                server.login(user, password)
                server.sendmail(user, [to_addr], message)
        return True, "Email sent"
    except Exception as e:
        return False, str(e)

def send_budget_alert(recipient_email, category, spent, limit):
    import smtplib
    from email.mime.text import MIMEText

    subject = f"⚠ Budget Exceeded for {category}"
    body = f"Your spending in '{category}' is ₹{spent:.2f}, exceeding your limit ₹{limit:.2f}."

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = recipient_email
    msg["To"] = recipient_email

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        # use your configured SMTP credentials
        server.login(recipient_email, "your-app-password")
        server.send_message(msg)

    print(f"📧 Alert sent to {recipient_email}")

def send_email_with_attachment(user_id, subject, body, attachment_path):
    """
    Send an email using SMTP settings stored for user_id and attach a single file.
    Returns (True, "ok") or (False, "error message")
    """
    settings = get_notification_settings(user_id)
    if not settings:
        return False, "No notification settings configured."

    to_addr = settings["email"]
    host = settings["smtp_host"]
    port = int(settings["smtp_port"])
    user = settings["smtp_user"]
    password = settings["smtp_pass"]
    use_tls = settings.get("use_tls", True)

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    # attach file if exists
    if attachment_path and os.path.isfile(attachment_path):
        try:
            with open(attachment_path, "rb") as f:
                data = f.read()
            maintype = "application"
            subtype = "octet-stream"
            # try to guess csv type
            if attachment_path.lower().endswith(".csv"):
                maintype = "text"
                subtype = "csv"
                # attach as bytes but set charset
                msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=os.path.basename(attachment_path))
            else:
                msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=os.path.basename(attachment_path))
        except Exception as e:
            return False, f"Failed to read attachment: {e}"
    else:
        # no file found — still send email without attachment
        pass

    try:
        if use_tls:
            context = ssl.create_default_context()
            with smtplib.SMTP(host, port, timeout=30) as server:
                server.starttls(context=context)
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=30) as server:
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        return True, "Email sent"
    except Exception as e:
        return False, str(e)
