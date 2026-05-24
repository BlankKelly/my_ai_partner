import { useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ChatPage } from './pages/ChatPage'
import { SkillManagerPage } from './pages/SkillManagerPage'
import { HistoryPage } from './components/History'
import { Sidebar } from './components/Sidebar'
import './App.css'
import './components/Sidebar/styles.css'
import './components/History/styles.css'

const queryClient = new QueryClient()

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="app">
          <Sidebar />
          
          {/* Mobile toggle */}
          <button 
            className="mobile-toggle"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            ☰
          </button>

          <div className="main-content">
            <Routes>
              <Route path="/" element={<ChatPage />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/skills" element={<SkillManagerPage />} />
            </Routes>
          </div>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
