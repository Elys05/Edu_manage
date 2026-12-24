import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { Header } from '../layout/header';
import { Assignment, Evaluation, GradeService, Row } from './grade-service';

const emptyForm = () => ({
  title: '',
  evaluation_type: 'DEVOIR',
  period: 'Trimestre 1',
  date: new Date().toLocaleDateString('en-CA'),
  max_score: 20,
  coefficient: 1,
  assignment: null as Assignment | null,
});

@Component({
  selector: 'app-grades',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Notes</h1>

      <div class="toolbar">
        <select [ngModel]="selected()" (ngModelChange)="open($event)" aria-label="Évaluation">
          <option [ngValue]="null">Choisir une évaluation</option>
          @for (e of evaluations(); track e.id) {
            <option [ngValue]="e">{{ e.classroom_name }} · {{ e.subject_name }} · {{ e.title }}</option>
          }
        </select>
        @if (assignments().length) {
          <button type="button" (click)="showForm.set(!showForm())">
            {{ showForm() ? 'Fermer' : 'Nouvelle évaluation' }}
          </button>
        }
      </div>

      @if (showForm()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="create(f)">
          <label>Classe et matière
            <select name="assignment" [(ngModel)]="form.assignment" required>
              @for (a of assignments(); track a) {
                <option [ngValue]="a">{{ a.classroom_name }} · {{ a.subject_name }}</option>
              }
            </select>
          </label>
          <label>Titre <input name="title" [(ngModel)]="form.title" required /></label>
          <label>Type
            <select name="evaluation_type" [(ngModel)]="form.evaluation_type">
              <option value="INTERRO">Interrogation</option>
              <option value="DEVOIR">Devoir</option>
              <option value="EXAMEN">Examen</option>
              <option value="TP">Travaux pratiques</option>
            </select>
          </label>
          <label>Période
            <select name="period" [(ngModel)]="form.period">
              <option>Trimestre 1</option>
              <option>Trimestre 2</option>
              <option>Trimestre 3</option>
            </select>
          </label>
          <label>Date <input name="date" type="date" [(ngModel)]="form.date" required /></label>
          <label>Barème <input name="max_score" type="number" min="1" [(ngModel)]="form.max_score" required /></label>
          <label>Coefficient <input name="coefficient" type="number" min="0.25" step="any" [(ngModel)]="form.coefficient" required /></label>
          <button [disabled]="f.invalid">Créer</button>
        </form>
      }

      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      @if (message()) {
        <p class="success" role="status">{{ message() }}</p>
      }

      @if (selected(); as e) {
        <p>{{ e.period }} · notes sur {{ +e.max_score }} · Entrée pour passer à l'élève suivant</p>
        <form #grid="ngForm" (ngSubmit)="save(e)">
          <div class="card table">
            <table>
              <thead><tr><th>Élève</th><th>Note</th><th>Appréciation</th></tr></thead>
              <tbody>
                @for (r of rows(); track r.student; let i = $index) {
                  <tr>
                    <td>{{ r.name }}</td>
                    <td>
                      <input class="score" type="number" min="0" [max]="+e.max_score" step="any"
                        [name]="'score' + r.student" [(ngModel)]="r.score" [attr.aria-label]="'Note de ' + r.name"
                        (keydown.enter)="nextInput($event, i)" (wheel)="$any($event.target).blur()" />
                    </td>
                    <td>
                      <input [name]="'comment' + r.student" [(ngModel)]="r.comment" maxlength="255"
                        [attr.aria-label]="'Appréciation de ' + r.name" />
                    </td>
                  </tr>
                } @empty {
                  <tr><td colspan="3">Aucun élève dans cette classe.</td></tr>
                }
              </tbody>
            </table>
          </div>
          <div class="toolbar">
            <button [disabled]="grid.invalid || saving()">{{ saving() ? 'Enregistrement…' : 'Enregistrer les notes' }}</button>
          </div>
        </form>
      }
    </main>
  `,
})
export class Grades {
  private api = inject(GradeService);

  form = emptyForm();
  evaluations = signal<Evaluation[]>([]);
  assignments = signal<Assignment[]>([]);
  selected = signal<Evaluation | null>(null);
  rows = signal<Row[]>([]);
  showForm = signal(false);
  saving = signal(false);
  error = signal('');
  message = signal('');

  constructor() {
    this.loadEvaluations();
    this.api.assignments().subscribe((a) => this.assignments.set(a));
  }

  loadEvaluations() {
    this.api.evaluations().subscribe({
      next: (list) => this.evaluations.set(list),
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  open(evaluation: Evaluation | null) {
    this.selected.set(evaluation);
    this.rows.set([]);
    this.error.set('');
    this.message.set('');
    if (!evaluation) return;
    this.api.rows(evaluation.id).subscribe({
      next: (rows) => {
        // Ignore la réponse si une autre évaluation a été choisie entre-temps
        if (this.selected()?.id === evaluation.id) this.rows.set(rows);
      },
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  create(form: NgForm) {
    const { assignment, ...values } = this.form;
    if (form.invalid || !assignment) return;
    this.error.set('');
    this.api
      .create({ ...values, classroom: assignment.classroom, subject: assignment.subject })
      .subscribe({
        next: (evaluation) => {
          this.form = emptyForm();
          this.showForm.set(false);
          this.evaluations.update((list) => [evaluation, ...list]);
          this.open(evaluation);
        },
        error: (e: HttpErrorResponse) => this.fail(e),
      });
  }

  save(evaluation: Evaluation) {
    this.saving.set(true);
    this.error.set('');
    this.message.set('');
    this.api.save(evaluation.id, this.rows()).subscribe({
      next: (rows) => {
        this.saving.set(false);
        this.rows.set(rows);
        this.message.set('Notes enregistrées.');
      },
      error: (e: HttpErrorResponse) => {
        this.saving.set(false);
        this.fail(e);
      },
    });
  }

  nextInput(event: Event, index: number) {
    event.preventDefault();
    const inputs = document.querySelectorAll<HTMLInputElement>('input.score');
    inputs[index + 1]?.focus();
  }

  private fail(e: HttpErrorResponse) {
    if (e.status === 403) this.error.set('Accès réservé aux enseignants et à l’administration.');
    else if (e.status === 400) this.error.set(Object.values(e.error).flat().join(' '));
    else this.error.set('Une erreur est survenue.');
  }
}
