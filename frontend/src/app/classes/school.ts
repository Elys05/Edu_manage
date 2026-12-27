import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { EMPTY, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { Page } from '../students/student-service';

interface Classroom {
  id: number;
  name: string;
  level: string;
  capacity: number;
  students_count: number;
  school_year_name: string;
  main_teacher_name: string | null;
}

interface Subject {
  id: number;
  name: string;
  code: string;
  coefficient: string;
}

interface Teacher {
  user: number;
  user_details: { first_name: string; last_name: string };
}

interface SchoolYear {
  id: number;
  name: string;
  is_current: boolean;
}

const emptyClass = () => ({
  name: '',
  level: 'Lycée',
  capacity: 45,
  school_year: null as number | null,
  main_teacher: null as number | null,
});

const emptySubject = () => ({ name: '', code: '', coefficient: 1 });

@Component({
  selector: 'app-school',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }

      <h1>Classes</h1>
      @if (canEdit()) {
        <form class="card fields" #cf="ngForm" (ngSubmit)="addClass(cf)">
          <label>Nom <input name="name" [(ngModel)]="classForm.name" required /></label>
          <label>Niveau
            <select name="level" [(ngModel)]="classForm.level">
              <option>Primaire</option>
              <option>Collège</option>
              <option>Lycée</option>
            </select>
          </label>
          <label>Capacité <input name="capacity" type="number" min="1" [(ngModel)]="classForm.capacity" required /></label>
          <label>Année scolaire
            <select name="school_year" [(ngModel)]="classForm.school_year" required>
              @for (y of years(); track y.id) {
                <option [ngValue]="y.id">{{ y.name }}</option>
              }
            </select>
          </label>
          <label>Professeur principal
            <select name="main_teacher" [(ngModel)]="classForm.main_teacher">
              <option [ngValue]="null">Aucun</option>
              @for (t of teachers(); track t.user) {
                <option [ngValue]="t.user">{{ t.user_details.last_name }} {{ t.user_details.first_name }}</option>
              }
            </select>
          </label>
          <button [disabled]="cf.invalid">Ajouter la classe</button>
        </form>
      }
      <div class="card table">
        <table>
          <thead><tr><th>Classe</th><th>Niveau</th><th>Année</th><th>Effectif</th><th>Professeur principal</th></tr></thead>
          <tbody>
            @for (c of classes(); track c.id) {
              <tr>
                <td>{{ c.name }}</td>
                <td>{{ c.level }}</td>
                <td>{{ c.school_year_name }}</td>
                <td>{{ c.students_count }} / {{ c.capacity }}</td>
                <td>{{ c.main_teacher_name || '—' }}</td>
              </tr>
            } @empty {
              <tr><td colspan="5">Aucune classe.</td></tr>
            }
          </tbody>
        </table>
      </div>

      <h1>Matières</h1>
      @if (canEdit()) {
        <form class="card fields" #sf="ngForm" (ngSubmit)="addSubject(sf)">
          <label>Nom <input name="name" [(ngModel)]="subjectForm.name" required /></label>
          <label>Code <input name="code" [(ngModel)]="subjectForm.code" required /></label>
          <label>Coefficient <input name="coefficient" type="number" min="0.25" step="any" [(ngModel)]="subjectForm.coefficient" required /></label>
          <button [disabled]="sf.invalid">Ajouter la matière</button>
        </form>
      }
      <div class="card table">
        <table>
          <thead><tr><th>Matière</th><th>Code</th><th>Coefficient</th></tr></thead>
          <tbody>
            @for (s of subjects(); track s.id) {
              <tr><td>{{ s.name }}</td><td>{{ s.code }}</td><td>{{ +s.coefficient }}</td></tr>
            } @empty {
              <tr><td colspan="3">Aucune matière.</td></tr>
            }
          </tbody>
        </table>
      </div>
    </main>
  `,
})
export class School {
  private http = inject(HttpClient);

  classForm = emptyClass();
  subjectForm = emptySubject();
  classes = signal<Classroom[]>([]);
  subjects = signal<Subject[]>([]);
  teachers = signal<Teacher[]>([]);
  years = signal<SchoolYear[]>([]);
  canEdit = signal(false);
  error = signal('');

  constructor() {
    this.loadClasses();
    this.loadSubjects();
    this.http.get<{ role: string }>('/api/auth/profile').subscribe((u) => {
      if (u.role !== 'ADMIN' && u.role !== 'GESTIONNAIRE') return;
      this.canEdit.set(true);
      this.all<Teacher>('/api/enseignants/').subscribe((t) => this.teachers.set(t));
      this.all<SchoolYear>('/api/school-years/').subscribe((y) => {
        this.years.set(y);
        this.classForm.school_year = y.find((year) => year.is_current)?.id ?? null;
      });
    });
  }

  addClass(form: NgForm) {
    if (form.invalid) return;
    this.add('/api/classes/', this.classForm, () => {
      this.classForm = { ...emptyClass(), school_year: this.classForm.school_year };
      this.loadClasses();
    });
  }

  addSubject(form: NgForm) {
    if (form.invalid) return;
    this.add('/api/matieres/', this.subjectForm, () => {
      this.subjectForm = emptySubject();
      this.loadSubjects();
    });
  }

  private loadClasses() {
    this.all<Classroom>('/api/classes/').subscribe((c) => this.classes.set(c));
  }

  private loadSubjects() {
    this.all<Subject>('/api/matieres/').subscribe((s) => this.subjects.set(s));
  }

  // Parcourt toutes les pages de l'API
  private all<T>(url: string) {
    const get = (page: number) => this.http.get<Page<T>>(url, { params: { page } });
    let page = 1;
    return get(1).pipe(
      expand((res) => (res.next ? get(++page) : EMPTY)),
      reduce((list, res) => list.concat(res.results), [] as T[]),
    );
  }

  private add(url: string, body: object, done: () => void) {
    this.error.set('');
    this.http.post(url, body).subscribe({
      next: done,
      error: (e: HttpErrorResponse) =>
        this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : "Échec de l'enregistrement."),
    });
  }
}
