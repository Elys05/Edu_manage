import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { EMPTY, Observable, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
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
  user_details: { first_name: string; last_name: string; email: string };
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
                  @if (editing() === t.id) {
                    <select multiple [(ngModel)]="selection" aria-label="Matières de l'enseignant">
                      @for (s of subjects(); track s.id) {
                        <option [ngValue]="s.id">{{ s.name }}</option>
                      }
                    </select>
                  } @else {
                    @for (s of t.subjects_details; track s.id; let last = $last) {
                      {{ s.name }}{{ last ? '' : ', ' }}
                    } @empty {
                      —
                    }
                  }
                </td>
                <td>
                  @if (editing() === t.id) {
                    <button type="button" (click)="save(t)">Valider</button>
                    <button type="button" (click)="editing.set(null)">Annuler</button>
                  } @else {
                    <button type="button" (click)="edit(t)">Matières</button>
                  }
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
  selection: number[] = [];
  teachers = signal<Teacher[]>([]);
  subjects = signal<Subject[]>([]);
  editing = signal<number | null>(null);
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

  edit(teacher: Teacher) {
    this.selection = [...teacher.subjects];
    this.editing.set(teacher.id);
  }

  save(teacher: Teacher) {
    this.send(this.http.patch(`/api/enseignants/${teacher.id}/`, { subjects: this.selection }), () =>
      this.editing.set(null),
    );
  }

  private send(request: Observable<unknown>, done: () => void) {
    this.error.set('');
    request.subscribe({
      next: () => {
        done();
        this.load();
      },
      error: (e: HttpErrorResponse) =>
        this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : "Échec de l'enregistrement."),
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
