import { Routes } from '@angular/router';
import { Attendance } from './attendance/attendance';
import { authGuard, homeGuard } from './auth/auth-guard';
import { Home } from './home/home';
import { School } from './classes/school';
import { Dashboard } from './dashboard/dashboard';
import { Grades } from './grades/grades';
import { Login } from './login/login';
import { Accounts } from './accounts/accounts';
import { Reports } from './reports/reports';
import { Notifications } from './notifications/notifications';
import { Profile } from './profile/profile';
import { Register } from './register/register';
import { Teachers } from './teachers/teachers';
import { Timetable } from './timetable/timetable';
import { ReportCards } from './report-cards/report-cards';
import { Students } from './students/students';

export const routes: Routes = [
  { path: 'accueil', component: Home },
  { path: 'login', component: Login },
  { path: 'inscription', component: Register },
  { path: '', component: Dashboard, canActivate: [homeGuard] },
  { path: 'eleves', component: Students, canActivate: [authGuard] },
  { path: 'notes', component: Grades, canActivate: [authGuard] },
  { path: 'bulletins', component: ReportCards, canActivate: [authGuard] },
  { path: 'classes', component: School, canActivate: [authGuard] },
  { path: 'enseignants', component: Teachers, canActivate: [authGuard] },
  { path: 'absences', component: Attendance, canActivate: [authGuard] },
  { path: 'emploi-du-temps', component: Timetable, canActivate: [authGuard] },
  { path: 'notifications', component: Notifications, canActivate: [authGuard] },
  { path: 'profil', component: Profile, canActivate: [authGuard] },
  { path: 'comptes', component: Accounts, canActivate: [authGuard] },
  { path: 'rapports', component: Reports, canActivate: [authGuard] },
  { path: '**', redirectTo: '' },
];
