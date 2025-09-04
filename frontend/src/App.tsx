import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { Layout } from '@/components/layout/Layout'
import { HomePage } from '@/pages/HomePage'
import { AssessmentPage } from '@/pages/AssessmentPage'
import { DocumentsPage } from '@/pages/DocumentsPage'
import { QuestionsPage } from '@/pages/QuestionsPage'

function App() {
    return (
        <Router>
            <Layout>
                <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/assessment" element={<AssessmentPage />} />
                    <Route path="/documents" element={<DocumentsPage />} />
                    <Route path="/questions" element={<QuestionsPage />} />
                </Routes>
            </Layout>
        </Router>
    )
}

export default App