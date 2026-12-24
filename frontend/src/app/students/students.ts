import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { Header } from '../layout/header';
import { NewStudent, Page, Student, StudentService } from './student-service';

const emptyStudent = (): NewStudent => ({
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  password: '',
  matricule: '',
  current_class_id: null,
});

@Component({
  selector: 'app-students',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Élèves</h1>

      <form class="toolbar" (ngSubmit)="load(1)">
        <input name="search" [(ngModel)]="search" placeholder="Nom, matricule ou email" />
        <button>Rechercher</button>
        @if (canAdd()) {
          <button type="button" (click)="showForm.set(!showForm())">
            {{ showForm() ? 'Fermer' : 'Ajouter un élève' }}
          </button>
        }
      </form>

      @if (showForm()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="add(f)">
          <label>Prénom <input name="first_name" [(ngModel)]="student.first_name" required /></label>
          <label>Nom <input name="last_name" [(ngModel)]="student.last_name" required /></label>
          <label>Matricule <input name="matricule" [(ngModel)]="student.matricule" required /></label>
          <label>Classe
            <select name="current_class_id" [(ngModel)]="student.current_class_id">
              <option [ngValue]="null">Sans classe</option>
              @for (c of classes(); track c.id) {
                <option [ngValue]="c.id">{{ c.name }}</option>
              }
            </select>
          </label>
          <label>Nom d'utilisateur <input name="username" [(ngModel)]="student.username" required /></label>
          <label>Email <input name="email" type="email" [(ngModel)]="student.email" required email /></label>
          <label>Mot de passe
            <input name="password" type="password" [(ngModel)]="student.password" required minlength="6" autocomplete="new-password" />
          </label>
          @for (e of formErrors(); track e) {
            <p class="error" role="alert">{{ e }}</p>
          }
          <button [disabled]="f.invalid || saving()">{{ saving() ? 'Enregistrement…' : 'Enregistrer' }}</button>
        </form>
      }

      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      } @else if (page(); as p) {
        <p>{{ p.count }} élève(s)</p>
        <div class="card table">
          <table>
            <thead><tr><th>Matricule</th><th>Nom</th><th>Prénom</th><th>Classe</th></tr></thead>
            <tbody>
              @for (s of p.results; track s.id) {
                <tr>
                  <td>{{ s.matricule }}</td>
                  <td>{{ s.user_details.last_name }}</td>
                  <td>{{ s.user_details.first_name }}</td>
                  <td>{{ s.classroom_name ?? '—' }}</td>
                </tr>
              } @empty {
                <tr><td colspan="4">Aucun élève trouvé.</td></tr>
              }
            </tbody>
          </table>
        </div>
        <div class="toolbar">
          <button [disabled]="!p.previous" (click)="load(current - 1)">Précédent</button>
          <span>Page {{ current }}</span>
          <button [disabled]="!p.next" (click)="load(current + 1)">Suivant</button>
        </div>
      } @else {
        <p>Chargement…</p>
      }
    </main>
  `,
})
export class Students {
  private api = inject(StudentService);

  search = '';
  current = 1;
  student = emptyStudent();
  page = signal<Page<Student> | null>(null);
  classes = signal<{ id: number; name: string }[]>([]);
  canAdd = signal(false);
  showForm = signal(false);
  saving = signal(false);
  error = signal('');
  formErrors = signal<string[]>([]);

  constructor() {
    this.load(1);
    this.api.profile().subscribe((user) => {
      if (user.role !== 'ADMIN' && user.role !== 'GESTIONNAIRE') return;
      this.canAdd.set(true);
      this.api.classes().subscribe((c) => this.classes.set(c.results));
    });
  }

  load(page: number) {
    this.error.set('');
    this.api.list(page, this.search).subscribe({
      next: (data) => {
        this.current = page;
        this.page.set(data);
      },
      error: () => this.error.set('Impossible de charger les élèves.'),
    });
  }

  add(form: NgForm) {
    this.saving.set(true);
    this.formErrors.set([]);
    this.api.create(this.student).subscribe({
      next: () => {
        this.saving.set(false);
        this.showForm.set(false);
        this.student = emptyStudent();
        this.load(1);
      },
      error: (e: HttpErrorResponse) => {
        this.saving.set(false);
        this.formErrors.set(
          e.status === 400
            ? Object.entries(e.error).map(([field, messages]) => `${field} : ${[messages].flat().join(' ')}`)
            : ["Échec de l'enregistrement."],
        );
      },
    });
  }
}
