import { HttpClient } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Header } from '../layout/header';

interface Row {
  classroom: number;
  name: string;
  school_year: string;
  students: number;
  graded: number;
  average: number | null;
  success_rate: number | null;
  best_student: string | null;
  absences: number;
  justifiees: number;
  retards: number;
}

@Component({
  selector: 'app-reports',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Rapports par classe</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      <div class="toolbar no-print">
        <select [(ngModel)]="period" (ngModelChange)="load()" aria-label="Période">
          <option>Trimestre 1</option>
          <option>Trimestre 2</option>
          <option>Trimestre 3</option>
        </select>
        <button type="button" (click)="print()">Imprimer</button>
        <button type="button" (click)="download()" [disabled]="!rows().length">Exporter (CSV)</button>
      </div>

      <div class="card table">
        <table>
          <thead>
            <tr>
              <th>Classe</th><th>Effectif</th><th>Moyenne</th><th>Réussite</th><th>Meilleur élève</th>
              <th>Absences</th><th>Justifiées</th><th>Retards</th>
            </tr>
          </thead>
          <tbody>
            @for (r of rows(); track r.classroom) {
              <tr>
                <td>{{ r.name }}<br /><small>{{ r.school_year }}</small></td>
                <td>{{ r.students }}</td>
                <td>{{ r.average ?? '—' }}</td>
                <td>{{ r.success_rate === null ? '—' : r.success_rate + ' %' }}</td>
                <td>{{ r.best_student ?? '—' }}</td>
                <td>{{ r.absences }}</td>
                <td>{{ r.justifiees }}</td>
                <td>{{ r.retards }}</td>
              </tr>
            } @empty {
              <tr><td colspan="8">Aucune classe.</td></tr>
            }
          </tbody>
        </table>
      </div>
      <p><small>Moyennes et réussite : élèves notés sur la période. Absences et retards : depuis le début.</small></p>
    </main>
  `,
})
export class Reports {
  private http = inject(HttpClient);

  period = 'Trimestre 1';
  rows = signal<Row[]>([]);
  error = signal('');

  constructor() {
    this.load();
  }

  load() {
    this.error.set('');
    this.http.get<Row[]>('/api/rapports/classes', { params: { period: this.period } }).subscribe({
      next: (rows) => this.rows.set(rows),
      error: () => this.error.set('Impossible de charger le rapport.'),
    });
  }

  print() {
    window.print();
  }

  download() {
    const head = ['Classe', 'Année', 'Effectif', 'Notés', 'Moyenne', 'Réussite (%)', 'Meilleur élève', 'Absences', 'Justifiées', 'Retards'];
    const lines = this.rows().map((r) => [
      r.name, r.school_year, r.students, r.graded, r.average, r.success_rate,
      r.best_student, r.absences, r.justifiees, r.retards,
    ]);
    // Point-virgule et BOM : ouverture directe dans Excel en français
    const cell = (value: unknown) => {
      let text = String(value ?? '');
      if (/^[=+\-@]/.test(text)) text = `'${text}`;
      return `"${text.replace(/"/g, '""')}"`;
    };
    const csv = '\ufeff' + [head, ...lines].map((line) => line.map(cell).join(';')).join('\r\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    link.download = `rapport ${this.period}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  }
}
