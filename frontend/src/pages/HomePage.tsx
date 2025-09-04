import { Link } from 'react-router-dom'

export function HomePage() {
    return (
        <div className="max-w-4xl mx-auto text-center">
            <h1 className="text-4xl font-bold mb-6">
                Welcome to RAG Interview Preparation
            </h1>

            <p className="text-xl text-muted-foreground mb-8">
                Generate personalized interview questions based on your resume and profile
                using advanced AI technology.
            </p>

            <div className="grid md:grid-cols-3 gap-6 mb-8">
                <div className="p-6 border rounded-lg">
                    <h3 className="text-lg font-semibold mb-2">1. Complete Assessment</h3>
                    <p className="text-muted-foreground">
                        Fill out a comprehensive profile assessment to help us understand your background.
                    </p>
                </div>

                <div className="p-6 border rounded-lg">
                    <h3 className="text-lg font-semibold mb-2">2. Upload Documents</h3>
                    <p className="text-muted-foreground">
                        Upload your resume and other relevant documents for analysis.
                    </p>
                </div>

                <div className="p-6 border rounded-lg">
                    <h3 className="text-lg font-semibold mb-2">3. Get Questions</h3>
                    <p className="text-muted-foreground">
                        Receive personalized interview questions across multiple categories.
                    </p>
                </div>
            </div>

            <Link
                to="/assessment"
                className="inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 bg-primary text-primary-foreground hover:bg-primary/90 h-10 px-4 py-2"
            >
                Get Started
            </Link>
        </div>
    )
}