import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { EMPTY, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { Page } from '../students/student-service';

interface Slot {
  id: number;
  classroom: number;
  classroom_name: string;
  subject_name: string;
  teacher_name: string;
  day_of_week: string;
  start_time: string;
  end_time: string;
  room_number: string;
}

interface Named {
  id: number;
  name: string;
}

interface Teacher {
  id: number;
  subjects: number[];
  user_details: { first_name: string; last_name: string };
}

const DAYS = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI'];

const emptySlot = () => ({
  classroom: null as number | null,
  subject: null as number | null,
  teacher: null as number | null,
  day_of_week: 'LUNDI',
  start_time: '08:00',
  end_time: '10:00',
  room_number: '',
});

@Component({
  selector: 'app-timetable',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Emploi du temps</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }

      @if (canEdit()) {
        <div class="toolbar">
          <select [ngModel]="filter()" (ngModelChange)="filter.set($event)" aria-label="Classe affichée">
            <option [ngValue]="null">Toutes les classes</option>
            @for (c of classes(); track c.id) {
              <option [ngValue]="c.id">{{ c.name }}</option>
            }
          </select>
          <button type="button" (click)="showForm.set(!showForm())">
            {{ showForm() ? 'Fermer' : 'Ajouter un créneau' }}
          </button>
        </div>
      }

      @if (showForm()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="add(f)">
          <label>Classe
            <select name="classroom" [(ngModel)]="form.classroom" required>
              @for (c of classes(); track c.id) {
                <option [ngValue]="c.id">{{ c.name }}</option>
              }
            </select>
          </label>
          <label>Enseignant
            <select name="teacher" [(ngModel)]="form.teacher" (ngModelChange)="form.subject = null" required>
              @for (t of teachers(); track t.id) {
                <option [ngValue]="t.id">{{ t.user_details.last_name }} {{ t.user_details.first_name }}</option>
              }
            </select>
          </label>
          <label>Matière
            <select name="subject" [(ngModel)]="form.subject" required>
              @for (s of teacherSubjects(); track s.id) {
                <option [ngValue]="s.id">{{ s.name }}</option>
              }
            </select>
          </label>
          <label>Jour
            <select name="day_of_week" [(ngModel)]="form.day_of_week">
              @for (d of days; track d) {
                <option [value]="d">{{ d }}</option>
              }
            </select>
          </label>
          <label>Début <input name="start_time" type="time" [(ngModel)]="form.start_time" required /></label>
          <label>Fin <input name="end_time" type="time" [(ngModel)]="form.end_time" required /></label>
          <label>Salle <input name="room_number" [(ngModel)]="form.room_number" /></label>
          <button [disabled]="f.invalid">Enregistrer</button>
        </form>
      }

      <div class="week">
        @for (day of week(); track day.name) {
          <section class="card">
            <h2>{{ day.name }}</h2>
            @for (s of day.slots; track s.id) {
              <div class="slot">
                <b>{{ s.start_time.slice(0, 5) }} – {{ s.end_time.slice(0, 5) }}</b>
                <span>{{ s.subject_name }}</span>
                <small>{{ s.classroom_name }} · {{ s.teacher_name }}</small>
                @if (s.room_number) {
                  <small>Salle {{ s.room_number }}</small>
                }
                @if (canEdit()) {
                  <button type="button" (click)="remove(s)">Supprimer</button>
                }
              </div>
            } @empty {
              <span>—</span>
            }
          </section>
        }
      </div>
    </main>
  `,
})
export class Timetable {
  private http = inject(HttpClient);

  days = DAYS;
  form = emptySlot();
  slots = signal<Slot[]>([]);
  classes = signal<Named[]>([]);
  subjects = signal<Named[]>([]);
  teachers = signal<Teacher[]>([]);
  filter = signal<number | null>(null);
  canEdit = signal(false);
  showForm = signal(false);
  error = signal('');

  week = computed(() => {
    const visible = this.slots().filter((s) => !this.filter() || s.classroom === this.filter());
    return DAYS.map((name) => ({ name, slots: visible.filter((s) => s.day_of_week === name) }));
  });

  constructor() {
    this.load();
    this.http.get<{ role: string }>('/api/auth/profile').subscribe((u) => {
      if (u.role !== 'ADMIN' && u.role !== 'GESTIONNAIRE') return;
      this.canEdit.set(true);
      this.all<Named>('/api/classes/').subscribe((c) => this.classes.set(c));
      this.all<Named>('/api/matieres/').subscribe((s) => this.subjects.set(s));
      this.all<Teacher>('/api/enseignants/').subscribe((t) => this.teachers.set(t));
    });
  }

  // Seules les matières de l'enseignant choisi sont proposées
  teacherSubjects() {
    const teacher = this.teachers().find((t) => t.id === this.form.teacher);
    return this.subjects().filter((s) => teacher?.subjects.includes(s.id));
  }

  load() {
    this.all<Slot>('/api/emplois-du-temps/').subscribe({
      next: (slots) => this.slots.set(slots),
      error: () => this.error.set("Impossible de charger l'emploi du temps."),
    });
  }

  add(form: NgForm) {
    if (form.invalid) return;
    this.error.set('');
    this.http.post('/api/emplois-du-temps/', this.form).subscribe({
      next: () => this.load(),
      error: (e: HttpErrorResponse) =>
        this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : "Échec de l'enregistrement."),
    });
  }

  remove(slot: Slot) {
    if (!confirm(`Supprimer ${slot.subject_name} du ${slot.day_of_week} ?`)) return;
    this.http.delete(`/api/emplois-du-temps/${slot.id}/`).subscribe({
      next: () => this.load(),
      error: () => this.error.set('Échec de la suppression.'),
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
