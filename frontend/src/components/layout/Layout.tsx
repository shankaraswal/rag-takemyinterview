import { ReactNode } from 'react'

interface LayoutProps {
    children: ReactNode
}

export function Layout({ children }: LayoutProps) {
    return (
        <div className="min-h-screen bg-background">
            <header className="border-b">
                <div className="container mx-auto px-4 py-4">
                    <h1 className="text-2xl font-bold text-primary">
                        RAG Interview Prep
                    </h1>
                </div>
            </header>

            <main className="container mx-auto px-4 py-8">
                {children}
            </main>

            <footer className="border-t mt-auto">
                <div className="container mx-auto px-4 py-4 text-center text-muted-foreground">
                    <p>&copy; 2024 RAG Interview Preparation Application</p>
                </div>
            </footer>
        </div>
    )
}