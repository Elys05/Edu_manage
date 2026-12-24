import { HttpClient } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { Auth } from '../auth/auth';

type Value = string | number | null;

interface Stats {
  user: { full_name: string; username: string; role: string };
  stats?: Record<string, Value>;
  student_info?: Record<string, Value>;
  children?: { id: number; full_name: string; class: string | null; average: number | null; absences: number }[];
}

const LABELS: Record<string, string> = {
  total_users: 'Utilisateurs',
  total_students: 'Élèves',
  total_teachers: 'Enseignants',
  total_classes: 'Classes',
  total_subjects: 'Matières',
  total_projects: 'Projets',
  total_absences_today: "Absences aujourd'hui",
  average_school_grade: "Moyenne de l'établissement",
  my_classes_count: 'Mes classes',
  evaluations_count: 'Évaluations',
  timetables_count: 'Créneaux de cours',
  matricule: 'Matricule',
  classroom: 'Classe',
  general_average: 'Moyenne générale',
  total_absences: 'Absences',
};

@Component({
  selector: 'app-dashboard',
  template: `
    <header>
      <strong>EduManage</strong>
      <button (click)="auth.logout()">Déconnexion</button>
    </header>
    <main>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      } @else if (data(); as d) {
        <h1>Bonjour {{ d.user.full_name || d.user.username }}</h1>
        <div class="grid">
          @for (item of items(); track item.label) {
            <section class="card">
              <span>{{ item.label }}</span>
              <b>{{ item.value ?? '—' }}</b>
            </section>
          }
          @for (child of d.children; track child.id) {
            <section class="card">
              <span>{{ child.full_name }} · {{ child.class ?? 'Sans classe' }}</span>
              <b>{{ child.average ?? '—' }}</b>
              <span>Absences : {{ child.absences }}</span>
            </section>
          }
        </div>
      } @else {
        <p>Chargement…</p>
      }
    </main>
  `,
})
export class Dashboard {
  auth = inject(Auth);
  data = signal<Stats | null>(null);
  items = signal<{ label: string; value: Value }[]>([]);
  error = signal('');

  constructor() {
    inject(HttpClient)
      .get<Stats>('/api/dashboard/stats')
      .subscribe({
        next: (d) => {
          const values = d.stats ?? d.student_info ?? {};
          this.items.set(Object.entries(values).map(([key, value]) => ({ label: LABELS[key] ?? key, value })));
          this.data.set(d);
        },
        error: () => this.error.set('Impossible de charger le tableau de bord.'),
      });
  }
}
