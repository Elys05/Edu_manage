import { DatePipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { Header } from '../layout/header';
import { Page } from '../students/student-service';
import { UnreadCounter } from './unread-counter';

interface Notice {
  id: number;
  title: string;
  message: string;
  sender_name: string | null;
  created_at: string;
  is_read: boolean;
}

const emptyNotice = () => ({ title: '', message: '', target_role: 'ALL' });

@Component({
  selector: 'app-notifications',
  imports: [FormsModule, DatePipe, Header],
  template: `
    <app-header />
    <main>
      <h1>Notifications</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }

      @if (canSend()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="send(f)">
          <label>Titre <input name="title" [(ngModel)]="form.title" required maxlength="200" /></label>
          <label>Destinataires
            <select name="target_role" [(ngModel)]="form.target_role">
              <option value="ALL">Tout le monde</option>
              <option value="ENSEIGNANT">Enseignants</option>
              <option value="ELEVE">Élèves</option>
              <option value="PARENT">Parents</option>
              <option value="GESTIONNAIRE">Gestionnaires</option>
            </select>
          </label>
          <label>Message <textarea name="message" rows="3" [(ngModel)]="form.message" required></textarea></label>
          <button [disabled]="f.invalid">Publier</button>
        </form>
      }

      @for (n of notices(); track n.id) {
        <article class="card notice" [class.unread]="!n.is_read">
          <strong>{{ n.title }}</strong>
          <p>{{ n.message }}</p>
          <small>{{ n.created_at | date: 'dd/MM/yyyy HH:mm' }} · {{ n.sender_name || 'Administration' }}</small>
          <div class="toolbar">
            @if (!n.is_read) {
              <button type="button" (click)="read(n)">Marquer comme lue</button>
            }
            @if (canSend()) {
              <button type="button" (click)="remove(n)">Supprimer</button>
            }
          </div>
        </article>
      } @empty {
        <p>Aucune notification.</p>
      }

      @if (hasMore()) {
        <button type="button" (click)="load(page + 1)">Voir plus</button>
      }
    </main>
  `,
})
export class Notifications {
  private http = inject(HttpClient);
  private unread = inject(UnreadCounter);

  form = emptyNotice();
  page = 1;
  notices = signal<Notice[]>([]);
  hasMore = signal(false);
  canSend = signal(false);
  error = signal('');

  constructor() {
    this.load(1);
    this.http
      .get<{ role: string }>('/api/auth/profile')
      .subscribe((u) => this.canSend.set(u.role === 'ADMIN' || u.role === 'GESTIONNAIRE'));
  }

  load(page: number) {
    this.http.get<Page<Notice>>('/api/notifications/', { params: { page } }).subscribe({
      next: (res) => {
        this.page = page;
        this.notices.update((list) => (page === 1 ? res.results : [...list, ...res.results]));
        this.hasMore.set(!!res.next);
      },
      error: () => this.error.set('Impossible de charger les notifications.'),
    });
  }

  send(form: NgForm) {
    if (form.invalid) return;
    this.error.set('');
    this.http.post('/api/notifications/', this.form).subscribe({
      next: () => {
        form.resetForm(emptyNotice());
        this.load(1);
      },
      error: (e: HttpErrorResponse) =>
        this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : "Échec de l'envoi."),
    });
  }

  read(notice: Notice) {
    this.http.post(`/api/notifications/${notice.id}/mark_as_read/`, {}).subscribe(() => {
      this.notices.update((list) => list.map((n) => (n.id === notice.id ? { ...n, is_read: true } : n)));
      this.unread.refresh();
    });
  }

  remove(notice: Notice) {
    if (!confirm(`Supprimer « ${notice.title} » ?`)) return;
    this.http.delete(`/api/notifications/${notice.id}/`).subscribe({
      next: () => {
        this.load(1);
        this.unread.refresh();
      },
      error: () => this.error.set('Échec de la suppression.'),
    });
  }
}
