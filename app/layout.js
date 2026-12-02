import "./globals.css";

export const metadata = { title: "UWindsor timetable planner" };
export const viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", colorScheme: "dark" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
