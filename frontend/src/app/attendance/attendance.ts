import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { EMPTY, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { Page } from '../students/student-service';

interface Row {
  student: number;
  name: string;
  status: string;
  reason: string;
  delay_minutes: number;
  saved: boolean;
}

interface Record_ {
  id: number;
  student_name: string;
  date: string;
  status: string;
  reason: string;
  delay_minutes: number;
}

const LABELS: Record<string, string> = {
  PRESENT: 'Présent',
  ABSENT: 'Absent',
  ABSENT_JUSTIFIE: 'Absent justifié',
  RETARD: 'En retard',
};

const today = () => new Date().toLocaleDateString('en-CA');

@Component({
  selector: 'app-attendance',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Absences</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      @if (message()) {
        <p class="success" role="status">{{ message() }}</p>
      }

      @if (role() === 'ELEVE' || role() === 'PARENT') {
        <div class="card table">
          <table>
            <thead><tr><th>Date</th><th>Élève</th><th>Statut</th><th>Motif</th></tr></thead>
            <tbody>
              @for (r of history(); track r.id) {
                <tr>
                  <td>{{ r.date }}</td>
                  <td>{{ r.student_name }}</td>
                  <td>{{ labels[r.status] }}{{ r.status === 'RETARD' ? ' (' + r.delay_minutes + ' min)' : '' }}</td>
                  <td>{{ r.reason || '—' }}</td>
                </tr>
              } @empty {
                <tr><td colspan="4">Aucune absence ni retard.</td></tr>
              }
            </tbody>
          </table>
        </div>
      } @else if (role()) {
        <div class="toolbar">
          <select [(ngModel)]="classroom" (ngModelChange)="load()" aria-label="Classe">
            <option [ngValue]="null">Choisir une classe</option>
            @for (c of classes(); track c.id) {
              <option [ngValue]="c.id">{{ c.name }}</option>
            }
          </select>
          <input type="date" [(ngModel)]="date" (ngModelChange)="load()" [max]="maxDate" aria-label="Date" />
        </div>

        @if (classroom && rows().length) {
          <p>{{ rows()[0].saved ? 'Appel déjà enregistré.' : 'Appel non enregistré : tous présents par défaut.' }}</p>
          <div class="card table">
            <table>
              <thead><tr><th>Élève</th><th>Statut</th><th>Retard (min)</th><th>Motif</th></tr></thead>
              <tbody>
                @for (r of rows(); track r.student) {
                  <tr>
                    <td>{{ r.name }}</td>
                    <td>
                      <select [(ngModel)]="r.status" [attr.aria-label]="'Statut de ' + r.name" [disabled]="locked(r)">
                        <option value="PRESENT">Présent</option>
                        <option value="ABSENT">Absent</option>
                        <option value="RETARD">En retard</option>
                        @if (isStaff() || r.status === 'ABSENT_JUSTIFIE') {
                          <option value="ABSENT_JUSTIFIE">Absent justifié</option>
                        }
                      </select>
                    </td>
                    <td>
                      @if (r.status === 'RETARD') {
                        <input class="score" type="number" min="0" max="600" [(ngModel)]="r.delay_minutes" aria-label="Minutes de retard" />
                      }
                    </td>
                    <td><input [(ngModel)]="r.reason" [disabled]="locked(r)" aria-label="Motif" /></td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
          <div class="toolbar">
            <button type="button" [disabled]="saving()" (click)="save()">
              {{ saving() ? 'Enregistrement…' : "Enregistrer l'appel" }}
            </button>
          </div>
        } @else if (classroom) {
          <p>Aucun élève dans cette classe.</p>
        }
      }
    </main>
  `,
})
export class Attendance {
  private http = inject(HttpClient);

  labels = LABELS;
  maxDate = today();
  date = today();
  classroom: number | null = null;
  role = signal('');
  classes = signal<{ id: number; name: string }[]>([]);
  rows = signal<Row[]>([]);
  history = signal<Record_[]>([]);
  saving = signal(false);
  error = signal('');
  message = signal('');

  constructor() {
    this.http.get<{ role: string }>('/api/auth/profile').subscribe((u) => {
      this.role.set(u.role);
      if (u.role === 'ELEVE' || u.role === 'PARENT') this.loadHistory();
      else {
        this.http
          .get<{ id: number; name: string }[]>('/api/absences/classes/')
          .subscribe((c) => this.classes.set(c));
      }
    });
  }

  isStaff() {
    return this.role() === 'ADMIN' || this.role() === 'GESTIONNAIRE';
  }

  locked(row: Row) {
    return !this.isStaff() && row.status === 'ABSENT_JUSTIFIE';
  }

  load() {
    this.rows.set([]);
    this.error.set('');
    this.message.set('');
    if (!this.classroom || !this.date) return;
    const asked = `${this.classroom}|${this.date}`;
    this.http.get<Row[]>('/api/absences/appel/', { params: this.params() }).subscribe({
      next: (rows) => {
        // Ignore une réponse arrivée après un changement de classe ou de date
        if (asked === `${this.classroom}|${this.date}`) this.rows.set(rows);
      },
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  save() {
    this.saving.set(true);
    this.error.set('');
    this.message.set('');
    this.http.put<Row[]>('/api/absences/appel/', this.rows(), { params: this.params() }).subscribe({
      next: (rows) => {
        this.saving.set(false);
        this.rows.set(rows);
        this.message.set('Appel enregistré.');
      },
      error: (e: HttpErrorResponse) => {
        this.saving.set(false);
        this.fail(e);
      },
    });
  }

  private params() {
    return { classroom: this.classroom!, date: this.date };
  }

  private loadHistory() {
    const get = (page: number) => this.http.get<Page<Record_>>('/api/absences/', { params: { page } });
    let page = 1;
    get(1)
      .pipe(
        expand((res) => (res.next ? get(++page) : EMPTY)),
        reduce((all, res) => all.concat(res.results), [] as Record_[]),
      )
      .subscribe({
        next: (all) => this.history.set(all.filter((r) => r.status !== 'PRESENT')),
        error: (e: HttpErrorResponse) => this.fail(e),
      });
  }

  private fail(e: HttpErrorResponse) {
    this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : 'Une erreur est survenue.');
  }
}
