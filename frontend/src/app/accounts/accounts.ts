import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule, NgForm } from '@angular/forms';
import { EMPTY, Observable, expand, reduce } from 'rxjs';
import { Header } from '../layout/header';
import { apiError } from '../shared/api-error';
import { Page } from '../students/student-service';

interface Account {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  role: string;
  is_active: boolean;
  fiche: 'ok' | 'manquante' | null;
}

interface Child {
  id: number;
  matricule: string;
  parent: number | null;
  user_details: { first_name: string; last_name: string };
}

const emptyAccount = () => ({
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  password: '',
  role: 'PARENT',
});

@Component({
  selector: 'app-accounts',
  imports: [FormsModule, Header],
  template: `
    <app-header />
    <main>
      <h1>Comptes</h1>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      @if (message()) {
        <p class="success" role="status">{{ message() }}</p>
      }

      <form class="toolbar" (ngSubmit)="load(1)">
        <input name="search" [(ngModel)]="search" placeholder="Nom, identifiant ou email" />
        <select name="role" [(ngModel)]="roleFilter" (ngModelChange)="load(1)" aria-label="Rôle">
          <option value="">Tous les rôles</option>
          @for (r of roles; track r.value) {
            <option [value]="r.value">{{ r.label }}</option>
          }
        </select>
        <button>Rechercher</button>
        <button type="button" (click)="showForm.set(!showForm())">
          {{ showForm() ? 'Fermer' : 'Nouveau compte' }}
        </button>
      </form>

      @if (showForm()) {
        <form class="card fields" #f="ngForm" (ngSubmit)="create(f)">
          <label>Prénom <input name="first_name" [(ngModel)]="form.first_name" required /></label>
          <label>Nom <input name="last_name" [(ngModel)]="form.last_name" required /></label>
          <label>Nom d'utilisateur <input name="username" [(ngModel)]="form.username" required /></label>
          <label>Email <input name="email" type="email" [(ngModel)]="form.email" required email /></label>
          <label>Mot de passe <input name="password" type="password" [(ngModel)]="form.password" required autocomplete="new-password" /></label>
          <label>Rôle
            <select name="role" [(ngModel)]="form.role">
              @for (r of roles; track r.value) {
                <option [value]="r.value">{{ r.label }}</option>
              }
            </select>
          </label>
          <button [disabled]="f.invalid">Créer</button>
        </form>
      }

      @if (linking(); as a) {
        <form class="card fields" #lf="ngForm" (ngSubmit)="link(a)">
          <strong>{{ a.role === 'PARENT' ? 'Enfants de' : 'Créer la fiche de' }} {{ a.first_name }} {{ a.last_name || a.username }}</strong>
          @if (a.role === 'PARENT') {
            <label>Élèves (Ctrl + clic pour plusieurs)
              <select name="children" multiple size="6" [(ngModel)]="children">
                @for (s of students(); track s.id) {
                  <option [ngValue]="s.id">{{ s.user_details.last_name }} {{ s.user_details.first_name }} ({{ s.matricule }})</option>
                }
              </select>
            </label>
          } @else {
            <label>Matricule <input name="matricule" [(ngModel)]="matricule" required /></label>
            @if (a.role === 'ELEVE') {
              <label>Classe
                <select name="current_class" [(ngModel)]="classroom">
                  <option [ngValue]="null">Sans classe</option>
                  @for (c of classes(); track c.id) {
                    <option [ngValue]="c.id">{{ c.name }}</option>
                  }
                </select>
              </label>
            }
          }
          <button [disabled]="lf.invalid">Enregistrer</button>
          <button type="button" (click)="linking.set(null)">Annuler</button>
        </form>
      }

      <div class="card table">
        <table>
          <thead><tr><th>Utilisateur</th><th>Nom</th><th>Rôle</th><th>État</th><th></th></tr></thead>
          <tbody>
            @for (a of accounts(); track a.id) {
              <tr>
                <td>{{ a.username }}<br /><small>{{ a.email }}</small></td>
                <td>{{ a.last_name }} {{ a.first_name }}</td>
                <td>
                  <select [ngModel]="a.role" (ngModelChange)="setRole(a, $event)" [attr.aria-label]="'Rôle de ' + a.username">
                    @for (r of roles; track r.value) {
                      <option [value]="r.value">{{ r.label }}</option>
                    }
                  </select>
                </td>
                <td>{{ a.is_active ? 'Actif' : 'Désactivé' }}</td>
                <td class="actions">
                  @if (a.role === 'PARENT') {
                    <button type="button" (click)="openLink(a)">Enfants</button>
                  } @else if (a.fiche === 'manquante') {
                    <button type="button" (click)="openLink(a)">Créer la fiche</button>
                  }
                  <button type="button" (click)="resetPassword(a)">Mot de passe</button>
                  <button type="button" [class.danger]="a.is_active" (click)="toggle(a)">
                    {{ a.is_active ? 'Désactiver' : 'Réactiver' }}
                  </button>
                </td>
              </tr>
            } @empty {
              <tr><td colspan="5">Aucun compte.</td></tr>
            }
          </tbody>
        </table>
      </div>
      <div class="toolbar">
        <button type="button" [disabled]="page === 1" (click)="load(page - 1)">Précédent</button>
        <span>Page {{ page }}</span>
        <button type="button" [disabled]="!hasNext()" (click)="load(page + 1)">Suivant</button>
      </div>
    </main>
  `,
})
export class Accounts {
  private http = inject(HttpClient);

  roles = [
    { value: 'ADMIN', label: 'Administrateur' },
    { value: 'GESTIONNAIRE', label: 'Gestionnaire' },
    { value: 'ENSEIGNANT', label: 'Enseignant' },
    { value: 'ELEVE', label: 'Élève' },
    { value: 'PARENT', label: 'Parent' },
  ];

  search = '';
  roleFilter = '';
  page = 1;
  form = emptyAccount();
  matricule = '';
  classroom: number | null = null;
  children: number[] = [];

  accounts = signal<Account[]>([]);
  students = signal<Child[]>([]);
  classes = signal<{ id: number; name: string }[]>([]);
  linking = signal<Account | null>(null);
  hasNext = signal(false);
  showForm = signal(false);
  error = signal('');
  message = signal('');

  constructor() {
    this.load(1);
  }

  load(page: number) {
    let params = new HttpParams().set('page', page).set('search', this.search);
    if (this.roleFilter) params = params.set('role', this.roleFilter);
    this.http.get<Page<Account>>('/api/users/', { params }).subscribe({
      next: (res) => {
        this.page = page;
        this.accounts.set(res.results);
        this.hasNext.set(!!res.next);
      },
      error: () => this.error.set('Accès réservé à l’administrateur.'),
    });
  }

  create(form: NgForm) {
    if (form.invalid) return;
    this.send(this.http.post('/api/users/', this.form), 'Compte créé.', () => {
      this.form = emptyAccount();
      this.showForm.set(false);
    });
  }

  setRole(account: Account, role: string) {
    this.send(this.http.patch(`/api/users/${account.id}/`, { role }), 'Rôle modifié.');
  }

  toggle(account: Account) {
    if (account.is_active && !confirm(`Désactiver le compte ${account.username} ?`)) return;
    this.send(this.http.patch(`/api/users/${account.id}/`, { is_active: !account.is_active }), 'Compte mis à jour.');
  }

  resetPassword(account: Account) {
    const password = prompt(`Nouveau mot de passe pour ${account.username} :`);
    if (!password) return;
    this.send(
      this.http.post(`/api/users/${account.id}/reset_password/`, { new_password: password }),
      'Mot de passe réinitialisé.',
    );
  }

  openLink(account: Account) {
    this.matricule = '';
    this.classroom = null;
    this.children = [];
    this.linking.set(account);
    if (account.role === 'PARENT') {
      this.all<Child>('/api/eleves/').subscribe((list) => {
        this.students.set(list);
        this.children = list.filter((s) => s.parent === account.id).map((s) => s.id);
      });
    } else {
      this.all<{ id: number; name: string }>('/api/classes/').subscribe((c) => this.classes.set(c));
    }
    scrollTo(0, 0);
  }

  link(account: Account) {
    const body =
      account.role === 'PARENT'
        ? { children: this.children }
        : { matricule: this.matricule, current_class: this.classroom };
    this.send(this.http.post(`/api/users/${account.id}/fiche/`, body), 'Rattachement enregistré.', () =>
      this.linking.set(null),
    );
  }

  private send(request: Observable<unknown>, success: string, done?: () => void) {
    this.error.set('');
    this.message.set('');
    request.subscribe({
      next: () => {
        done?.();
        this.message.set(success);
        this.load(this.page);
      },
      error: (e: HttpErrorResponse) => {
        this.error.set(apiError(e));
        // Recharge pour annuler un choix refusé (rôle, par exemple)
        this.accounts.set([]);
        this.load(this.page);
        scrollTo(0, 0);
      },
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
