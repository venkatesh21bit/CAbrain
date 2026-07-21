import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'P&ID Verification Engine',
  description: 'Upload and verify P&ID diagrams with advanced image viewing capabilities',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="overflow-hidden">{children}</body>
    </html>
  )
}
