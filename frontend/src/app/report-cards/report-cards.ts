import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { EMPTY, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { Page } from '../students/student-service';

interface ReportCard {
  id: number;
  student_name: string;
  student_matricule: string;
  classroom: number;
  classroom_name: string;
  period: string;
  general_average: string;
  rank: number;
  total_students: number;
  decision: string;
}

interface SubjectAverage {
  subject: string;
  coefficient: number;
  average: number;
}

@Component({
  selector: 'app-report-cards',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1 class="no-print">Bulletins</h1>

      <div class="toolbar no-print">
        @if (role() !== 'ELEVE' && role() !== 'PARENT') {
          <select [(ngModel)]="classroom" (ngModelChange)="load()" aria-label="Classe">
            <option [ngValue]="null">Toutes les classes</option>
            @for (c of classes(); track c.id) {
              <option [ngValue]="c.id">{{ c.name }}</option>
            }
          </select>
        }
        <select [(ngModel)]="period" (ngModelChange)="load()" aria-label="Période">
          <option>Trimestre 1</option>
          <option>Trimestre 2</option>
          <option>Trimestre 3</option>
        </select>
        @if (role() === 'ADMIN' || role() === 'GESTIONNAIRE') {
          <button type="button" [disabled]="!classroom || busy()" (click)="generate()">
            {{ busy() ? 'Calcul…' : 'Générer les bulletins' }}
          </button>
          @if (!classroom) {
            <span>Choisissez une classe pour générer.</span>
          }
        }
      </div>

      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      @if (message()) {
        <p class="success no-print" role="status">{{ message() }}</p>
      }

      @if (selected(); as s) {
        <section class="card">
          <h2>{{ s.student_name }}</h2>
          <p>{{ s.student_matricule }} · {{ s.classroom_name }} · {{ s.period }}</p>
          <table>
            <thead><tr><th>Matière</th><th>Coef.</th><th>Moyenne /20</th></tr></thead>
            <tbody>
              @for (d of details(); track d.subject) {
                <tr><td>{{ d.subject }}</td><td>{{ d.coefficient }}</td><td>{{ d.average }}</td></tr>
              }
            </tbody>
          </table>
          <p>
            <b>Moyenne générale : {{ s.general_average }}</b> · Rang : {{ s.rank }} sur {{ s.total_students }} ·
            {{ s.decision }}
          </p>
          <div class="toolbar no-print">
            <button type="button" (click)="print()">Imprimer</button>
            <button type="button" (click)="selected.set(null)">Retour à la liste</button>
          </div>
        </section>
      } @else {
        <div class="card table">
          <table>
            <thead><tr><th>Rang</th><th>Élève</th><th>Classe</th><th>Moyenne</th><th>Mention</th><th></th></tr></thead>
            <tbody>
              @for (c of cards(); track c.id) {
                <tr>
                  <td>{{ c.rank }}</td>
                  <td>{{ c.student_name }}</td>
                  <td>{{ c.classroom_name }}</td>
                  <td>{{ c.general_average }}</td>
                  <td>{{ c.decision }}</td>
                  <td><button type="button" (click)="open(c)">Voir</button></td>
                </tr>
              } @empty {
                <tr><td colspan="6">Aucun bulletin pour cette période.</td></tr>
              }
            </tbody>
          </table>
        </div>
      }
    </main>
  `,
})
export class ReportCards {
  private http = inject(HttpClient);

  classroom: number | null = null;
  period = 'Trimestre 1';
  role = signal('');
  classes = signal<{ id: number; name: string }[]>([]);
  cards = signal<ReportCard[]>([]);
  selected = signal<ReportCard | null>(null);
  details = signal<SubjectAverage[]>([]);
  busy = signal(false);
  error = signal('');
  message = signal('');

  constructor() {
    this.http.get<{ role: string }>('/api/auth/profile').subscribe((u) => this.role.set(u.role));
    this.http
      .get<Page<{ id: number; name: string }>>('/api/classes/')
      .subscribe((c) => this.classes.set(c.results));
    this.load();
  }

  load() {
    this.selected.set(null);
    this.error.set('');
    this.message.set('');
    const params: Record<string, string | number> = { period: this.period };
    if (this.classroom) params['classroom'] = this.classroom;

    const get = (page: number) =>
      this.http.get<Page<ReportCard>>('/api/bulletins/', { params: { ...params, page } });
    let page = 1;
    get(1)
      .pipe(
        expand((res) => (res.next ? get(++page) : EMPTY)),
        reduce((all, res) => all.concat(res.results), [] as ReportCard[]),
      )
      .subscribe({
        next: (cards) => this.cards.set(cards),
        error: () => this.error.set('Impossible de charger les bulletins.'),
      });
  }

  generate() {
    this.busy.set(true);
    this.error.set('');
    this.http
      .post<{ message: string }>('/api/bulletins/calculate_for_class/', {
        classroom_id: this.classroom,
        period: this.period,
      })
      .subscribe({
        next: (res) => {
          this.busy.set(false);
          this.load();
          this.message.set(res.message);
        },
        error: (e: HttpErrorResponse) => {
          this.busy.set(false);
          this.error.set(e.error?.message ?? 'Échec de la génération.');
        },
      });
  }

  open(card: ReportCard) {
    this.details.set([]);
    this.selected.set(card);
    this.http.get<SubjectAverage[]>(`/api/bulletins/${card.id}/details/`).subscribe({
      next: (d) => this.details.set(d),
      error: () => this.error.set('Impossible de charger le détail.'),
    });
  }

  print() {
    window.print();
  }
}
