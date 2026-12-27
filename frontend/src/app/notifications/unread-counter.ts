import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';

// Nombre de notifications non lues, partagé entre l'en-tête et la page
@Injectable({ providedIn: 'root' })
export class UnreadCounter {
  private http = inject(HttpClient);
  count = signal(0);

  refresh() {
    this.http
      .get<{ count: number }>('/api/notifications/unread_count/')
      .subscribe((res) => this.count.set(res.count));
  }
}
