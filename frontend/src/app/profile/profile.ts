import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { Header } from '../layout/header';

interface Account {
  username: string;
  role: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  address: string;
}

const emptyPasswords = () => ({ old_password: '', new_password: '', confirm: '' });

@Component({
  selector: 'app-profile',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Mon profil</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      @if (message()) {
        <p class="success" role="status">{{ message() }}</p>
      }

      @if (account(); as a) {
        <p>{{ a.username }} · {{ a.role }}</p>
        <form class="card fields" #f="ngForm" (ngSubmit)="save(f, a)">
          <label>Prénom <input name="first_name" [(ngModel)]="a.first_name" /></label>
          <label>Nom <input name="last_name" [(ngModel)]="a.last_name" /></label>
          <label>Email <input name="email" type="email" [(ngModel)]="a.email" required email /></label>
          <label>Téléphone <input name="phone" [(ngModel)]="a.phone" /></label>
          <label>Adresse <input name="address" [(ngModel)]="a.address" /></label>
          <button [disabled]="f.invalid">Enregistrer</button>
        </form>

        <h2>Changer le mot de passe</h2>
        <form class="card fields" #p="ngForm" (ngSubmit)="changePassword(p)">
          <label>Ancien mot de passe
            <input name="old_password" type="password" [(ngModel)]="passwords.old_password" required autocomplete="current-password" />
          </label>
          <label>Nouveau mot de passe
            <input name="new_password" type="password" [(ngModel)]="passwords.new_password" required minlength="6" autocomplete="new-password" />
          </label>
          <label>Confirmation
            <input name="confirm" type="password" [(ngModel)]="passwords.confirm" required autocomplete="new-password" />
          </label>
          <button [disabled]="p.invalid">Changer</button>
        </form>
      }
    </main>
  `,
})
export class Profile {
  private http = inject(HttpClient);

  passwords = emptyPasswords();
  account = signal<Account | null>(null);
  error = signal('');
  message = signal('');

  constructor() {
    this.http.get<Account>('/api/auth/profile').subscribe({
      next: (a) => this.account.set(a),
      error: () => this.error.set('Impossible de charger le profil.'),
    });
  }

  save(form: NgForm, a: Account) {
    if (form.invalid) return;
    this.reset();
    const { first_name, last_name, email, phone, address } = a;
    this.http.put('/api/auth/profile', { first_name, last_name, email, phone, address }).subscribe({
      next: () => this.message.set('Profil mis à jour.'),
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  changePassword(form: NgForm) {
    if (form.invalid) return;
    this.reset();
    const { old_password, new_password, confirm } = this.passwords;
    if (new_password !== confirm) {
      this.error.set('Les mots de passe ne correspondent pas.');
      return;
    }
    this.http.post('/api/auth/password', { old_password, new_password }).subscribe({
      next: () => {
        form.resetForm(emptyPasswords());
        this.message.set('Mot de passe modifié.');
      },
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  private reset() {
    this.error.set('');
    this.message.set('');
  }

  private fail(e: HttpErrorResponse) {
    this.error.set(e.status === 400 ? Object.values(e.error).flat().join(' ') : "Échec de l'enregistrement.");
  }
}
