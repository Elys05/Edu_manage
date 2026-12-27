import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { EMPTY, Observable, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { apiError } from '../shared/api-error';
import { Page } from '../students/student-service';

interface Subject {
  id: number;
  name: string;
}

interface Teacher {
  id: number;
  matricule: string;
  speciality: string;
  subjects: number[];
  subjects_details: Subject[];
  user_details: { first_name: string; last_name: string; email: string; phone: string };
}

const emptyTeacher = () => ({
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  password: '',
  matricule: '',
  speciality: '',
  subject_ids: [] as number[],
});

interface TeacherEdit {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  matricule: string;
  speciality: string;
  subjects: number[];
}

@Component({
  selector: 'app-teachers',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Enseignants</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }

      <div class="toolbar">
        <button type="button" (click)="showForm.set(!showForm())">
          {{ showForm() ? 'Fermer' : 'Ajouter un enseignant' }}
        </button>
      </div>

      @if (showForm()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="add(f)">
          <label>Prénom <input name="first_name" [(ngModel)]="form.first_name" required /></label>
          <label>Nom <input name="last_name" [(ngModel)]="form.last_name" required /></label>
          <label>Matricule <input name="matricule" [(ngModel)]="form.matricule" required /></label>
          <label>Spécialité <input name="speciality" [(ngModel)]="form.speciality" /></label>
          <label>Matières
            <select name="subject_ids" multiple [(ngModel)]="form.subject_ids">
              @for (s of subjects(); track s.id) {
                <option [ngValue]="s.id">{{ s.name }}</option>
              }
            </select>
          </label>
          <label>Nom d'utilisateur <input name="username" [(ngModel)]="form.username" required /></label>
          <label>Email <input name="email" type="email" [(ngModel)]="form.email" required email /></label>
          <label>Mot de passe
            <input name="password" type="password" [(ngModel)]="form.password" required minlength="6" autocomplete="new-password" />
          </label>
          <button [disabled]="f.invalid">Enregistrer</button>
        </form>
      }

      @if (editing(); as e) {
        <form class="card fields" #ef="ngForm" (ngSubmit)="save(ef)">
          <label>Prénom <input name="first_name" [(ngModel)]="e.first_name" required /></label>
          <label>Nom <input name="last_name" [(ngModel)]="e.last_name" required /></label>
          <label>Matricule <input name="matricule" [(ngModel)]="e.matricule" required /></label>
          <label>Spécialité <input name="speciality" [(ngModel)]="e.speciality" /></label>
          <label>Email <input name="email" type="email" [(ngModel)]="e.email" required email /></label>
          <label>Téléphone <input name="phone" [(ngModel)]="e.phone" /></label>
          <label>Matières
            <select name="subjects" multiple [(ngModel)]="e.subjects">
              @for (s of subjects(); track s.id) {
                <option [ngValue]="s.id">{{ s.name }}</option>
              }
            </select>
          </label>
          <button [disabled]="ef.invalid">Enregistrer les modifications</button>
          <button type="button" (click)="editing.set(null)">Annuler</button>
        </form>
      }

      <div class="card table">
        <table>
          <thead><tr><th>Matricule</th><th>Nom</th><th>Email</th><th>Matières</th><th></th></tr></thead>
          <tbody>
            @for (t of teachers(); track t.id) {
              <tr>
                <td>{{ t.matricule }}</td>
                <td>{{ t.user_details.last_name }} {{ t.user_details.first_name }}</td>
                <td>{{ t.user_details.email }}</td>
                <td>
                  @for (s of t.subjects_details; track s.id; let last = $last) {
                    {{ s.name }}{{ last ? '' : ', ' }}
                  } @empty {
                    —
                  }
                </td>
                <td class="actions">
                  <button type="button" (click)="edit(t)">Modifier</button>
                  <button type="button" class="danger" (click)="remove(t)">Supprimer</button>
                </td>
              </tr>
            } @empty {
              <tr><td colspan="5">Aucun enseignant.</td></tr>
            }
          </tbody>
        </table>
      </div>
      <p>Pour choisir plusieurs matières, maintenez la touche Ctrl en cliquant.</p>
    </main>
  `,
})
export class Teachers {
  private http = inject(HttpClient);

  form = emptyTeacher();
  teachers = signal<Teacher[]>([]);
  subjects = signal<Subject[]>([]);
  editing = signal<TeacherEdit | null>(null);
  showForm = signal(false);
  error = signal('');

  constructor() {
    this.load();
    this.all<Subject>('/api/matieres/').subscribe((s) => this.subjects.set(s));
  }

  load() {
    this.all<Teacher>('/api/enseignants/').subscribe({
      next: (t) => this.teachers.set(t),
      error: () => this.error.set('Impossible de charger les enseignants.'),
    });
  }

  add(form: NgForm) {
    if (form.invalid) return;
    this.send(this.http.post('/api/enseignants/', this.form), () => {
      this.form = emptyTeacher();
      this.showForm.set(false);
    });
  }

  edit(t: Teacher) {
    const { first_name, last_name, email, phone } = t.user_details;
    const { id, matricule, speciality } = t;
    this.error.set('');
    this.editing.set({ id, matricule, speciality, subjects: [...t.subjects], first_name, last_name, email, phone });
  }

  save(form: NgForm) {
    const current = this.editing();
    if (form.invalid || !current) return;
    const { id, ...changes } = current;
    this.send(this.http.patch(`/api/enseignants/${id}/`, changes), () => this.editing.set(null));
  }

  remove(t: Teacher) {
    const name = `${t.user_details.first_name} ${t.user_details.last_name}`;
    if (!confirm(`Supprimer définitivement ${name} et son compte ?`)) return;
    this.send(this.http.delete(`/api/enseignants/${t.id}/`), () => this.editing.set(null));
  }

  private send(request: Observable<unknown>, done: () => void) {
    this.error.set('');
    request.subscribe({
      next: () => {
        done();
        this.load();
      },
      error: (e: HttpErrorResponse) => this.error.set(apiError(e)),
    });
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
}
