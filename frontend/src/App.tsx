import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './app/AuthContext'
import { GuestOnly, HomeRoute, RequireAuth, RequireRole } from './app/guards'
import { ToastProvider } from './app/ToastContext'
import AppLayout from './layouts/AppLayout'
import AcceptInvite from './pages/AcceptInvite'
import AdminOrganizationDetail from './pages/AdminOrganizationDetail'
import AdminOverview from './pages/AdminOverview'
import BrandVoice from './pages/BrandVoice'
import ContentCalendar from './pages/ContentCalendar'
import ContentEditor from './pages/ContentEditor'
import ContentLibrary from './pages/ContentLibrary'
import ContentStudio from './pages/ContentStudio'
import Login from './pages/Login'
import ManageTeam from './pages/ManageTeam'
import Register from './pages/Register'
import ReviewQueue from './pages/ReviewQueue'
import Settings from './pages/Settings'

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route element={<GuestOnly />}>
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
            </Route>

            {/* Invitation links work for signed-out people, so this route is outside GuestOnly/RequireAuth. */}
            <Route path="/invite/:token" element={<AcceptInvite />} />

            <Route element={<RequireAuth />}>
              <Route element={<AppLayout />}>
                <Route index element={<HomeRoute />} />
                <Route path="settings" element={<Settings />} />

                <Route element={<RequireRole roles={['owner', 'marketer', 'reviewer']} />}>
                  <Route path="library" element={<ContentLibrary />} />
                  <Route path="content/:id" element={<ContentEditor />} />
                </Route>

                <Route element={<RequireRole roles={['owner']} />}>
                  <Route path="team" element={<ManageTeam />} />
                </Route>

                <Route element={<RequireRole roles={['platform_admin']} />}>
                  <Route path="admin" element={<AdminOverview />} />
                  <Route path="admin/organizations/:id" element={<AdminOrganizationDetail />} />
                </Route>

                <Route element={<RequireRole roles={['owner', 'marketer']} />}>
                  <Route path="studio" element={<ContentStudio />} />
                  <Route path="brands" element={<BrandVoice />} />
                  <Route path="calendar" element={<ContentCalendar />} />
                </Route>

                <Route element={<RequireRole roles={['reviewer']} />}>
                  <Route path="reviews" element={<ReviewQueue />} />
                </Route>
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
