import type { ReactNode } from "react";
import type { Metadata } from "next";
import { connection } from "next/server";
import "./globals.css";

export const metadata: Metadata = {
    title: "Cổng tài khoản | Auth API",
    description: "Demo đăng ký và đăng nhập với Auth API.",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
    await connection();
    return (
        <html lang="vi">
            <body>{children}</body>
        </html>
    );
}
