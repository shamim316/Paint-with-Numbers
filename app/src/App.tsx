import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Home from './pages/Home'
import Player from './pages/Player'
import AuthPage from './pages/AuthPage'
import MyGallery from './pages/MyGallery'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/puzzle/:id" element={<Player />} />
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/gallery" element={<MyGallery />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </BrowserRouter>
  )
}
