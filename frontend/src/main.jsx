import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App, { preloadPage } from './App.jsx'

// a page with its own file is loaded first, so the app takes over from the words of the page's file without a gap.
// if it can't be loaded, the app says so in its place
preloadPage(window.location.pathname).catch(() => {}).finally(() => {
  createRoot(document.getElementById('root')).render(
    <StrictMode>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </StrictMode>,
  )
})
