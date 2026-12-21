"use client";

import { type FormEvent, useState } from "react";

type Mode = "login" | "register";
type User = { full_name: string; email: string };
type Feedback = { kind: "success" | "error"; message: string };

const errorMessages: Record<number, string> = {
    401: "Email hoặc mật khẩu không đúng.",
    403: "Tài khoản của bạn hiện không hoạt động.",
    409: "Email này đã được đăng ký.",
    422: "Vui lòng kiểm tra lại thông tin đã nhập.",
    502: "Không kết nối được với máy chủ. Vui lòng thử lại.",
};

export default function Home() {
    const [mode, setMode] = useState<Mode>("login");
    const [email, setEmail] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [pending, setPending] = useState(false);
    const [feedback, setFeedback] = useState<Feedback | null>(null);
    const [user, setUser] = useState<User | null>(null);
    const registering = mode === "register";
    const action = registering ? "Đăng ký" : "Đăng nhập";

    function changeMode(nextMode: Mode) {
        setMode(nextMode);
        setShowPassword(false);
        setFeedback(null);
    }

    async function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (pending) return;

        const form = new FormData(event.currentTarget);
        const fullName = String(form.get("full_name") ?? "").trim();
        if (registering && fullName.length < 2) {
            setFeedback({ kind: "error", message: "Họ và tên cần có ít nhất 2 ký tự." });
            return;
        }

        setFeedback(null);
        setPending(true);

        try {
            const credentials = { email: email.trim(), password: form.get("password") };
            const response = await fetch(`/ui/auth/${mode}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(registering ? { ...credentials, full_name: fullName } : credentials),
            });

            if (!response.ok) {
                setFeedback({
                    kind: "error",
                    message: errorMessages[response.status] ?? "Có lỗi xảy ra. Vui lòng thử lại.",
                });
                return;
            }

            if (registering) {
                changeMode("login");
                setFeedback({ kind: "success", message: "Tạo tài khoản thành công. Bạn có thể đăng nhập ngay." });
            } else {
                const account: User = await response.json();
                setUser(account);
                setShowPassword(false);
            }
        } catch {
            setFeedback({ kind: "error", message: errorMessages[502] });
        } finally {
            setPending(false);
        }
    }

    return (
        <main className="auth-shell">
            <aside className="brand-panel">
                <div className="brand-name"><span aria-hidden="true">A</span> Auth API</div>
                <div className="brand-art" aria-hidden="true">
                    <div className="orbit orbit-outer" />
                    <div className="orbit orbit-middle" />
                    <div className="orbit orbit-inner" />
                    <div className="lock-tile"><div className="lock-icon" /></div>
                </div>
                <div className="brand-copy">
                    <h2>Cổng tài khoản</h2>
                    <p>Demo xác thực với Next.js và FastAPI.</p>
                </div>
            </aside>

            <section className="auth-panel" aria-labelledby="auth-title">
                {user ? (
                    <div className="auth-content">
                        <div className="success-mark" aria-hidden="true">✓</div>
                        <header className="auth-header">
                            <h1 id="auth-title">Đăng nhập thành công</h1>
                            <p>Chào mừng, {user.full_name}!</p>
                        </header>
                        <dl className="account-details">
                            <dt>Email tài khoản</dt>
                            <dd>{user.email}</dd>
                        </dl>
                        <button className="primary-button" type="button" onClick={() => setUser(null)}>
                            Quay về màn hình đăng nhập
                        </button>
                    </div>
                ) : (
                    <div className="auth-content">
                        <header className="auth-header">
                            <h1 id="auth-title">{registering ? "Tạo tài khoản" : "Đăng nhập"}</h1>
                            <p>{registering ? "Điền thông tin bên dưới để đăng ký." : "Nhập email và mật khẩu để tiếp tục."}</p>
                        </header>

                        <div className="mode-switch" role="group" aria-label="Chọn thao tác">
                            <button type="button" aria-pressed={!registering} disabled={pending} onClick={() => changeMode("login")}>
                                Đăng nhập
                            </button>
                            <button type="button" aria-pressed={registering} disabled={pending} onClick={() => changeMode("register")}>
                                Đăng ký
                            </button>
                        </div>

                        {feedback && (
                            <p className={`feedback ${feedback.kind}`} role={feedback.kind === "error" ? "alert" : "status"}>
                                {feedback.message}
                            </p>
                        )}

                        <form onSubmit={submit} aria-busy={pending}>
                            <fieldset key={mode} disabled={pending}>
                                {registering && (
                                    <div className="field">
                                        <label htmlFor="full-name">Họ và tên</label>
                                        <input id="full-name" name="full_name" autoComplete="name" placeholder="Nguyễn Văn An" minLength={2} maxLength={100} required />
                                    </div>
                                )}
                                <div className="field">
                                    <label htmlFor="email">Email</label>
                                    <input id="email" name="email" type="email" autoComplete="username" placeholder="ban@example.com" value={email} onChange={(event) => setEmail(event.target.value)} required />
                                </div>
                                <div className="field">
                                    <label htmlFor="password">Mật khẩu</label>
                                    <div className="password-field">
                                        <input
                                            id="password"
                                            name="password"
                                            type={showPassword ? "text" : "password"}
                                            autoComplete={registering ? "new-password" : "current-password"}
                                            placeholder="Nhập mật khẩu"
                                            minLength={registering ? 8 : undefined}
                                            maxLength={registering ? 128 : undefined}
                                            aria-describedby={registering ? "password-hint" : undefined}
                                            required
                                        />
                                        <button type="button" aria-controls="password" onClick={() => setShowPassword(!showPassword)}>
                                            {showPassword ? "Ẩn" : "Hiện"}<span className="sr-only"> mật khẩu</span>
                                        </button>
                                    </div>
                                    {registering && <p id="password-hint" className="field-hint">Từ 8 đến 128 ký tự.</p>}
                                </div>
                                <button type="submit" className="primary-button">
                                    {pending ? "Đang xử lý…" : action}
                                </button>
                            </fieldset>
                        </form>
                    </div>
                )}
            </section>
        </main>
    );
}
