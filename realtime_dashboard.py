# -*- coding: utf-8 -*-
"""
VENDEXA - Dashboard de Analytics em Tempo Real
Dashboard interativo com métricas atualizadas em tempo real
"""

import os
import json
import time
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict, deque
import random

class MetricCollector:
    """Coletor de métricas em tempo real"""
    
    def __init__(self, max_history: int = 1000):
        """Inicializa coletor
        
        Args:
            max_history: Máximo de pontos no histórico
        """
        self.max_history = max_history
        
        # Métricas em tempo real
        self.metrics = {
            'leads_total': 0,
            'leads_today': 0,
            'leads_this_week': 0,
            'leads_this_month': 0,
            'conversions_total': 0,
            'conversions_today': 0,
            'conversion_rate': 0.0,
            'revenue_total': 0.0,
            'revenue_today': 0.0,
            'active_users': 0,
            'api_requests': 0,
            'api_requests_per_minute': 0,
            'avg_response_time': 0.0,
            'error_rate': 0.0
        }
        
        # Histórico de métricas (time series)
        self.history = {
            'leads': deque(maxlen=max_history),
            'conversions': deque(maxlen=max_history),
            'revenue': deque(maxlen=max_history),
            'active_users': deque(maxlen=max_history),
            'api_requests': deque(maxlen=max_history),
            'response_time': deque(maxlen=max_history)
        }
        
        # Eventos recentes
        self.recent_events = deque(maxlen=100)
        
        # Top performers
        self.top_leads = []
        self.top_products = []
        self.top_sources = []
        
        # Lock para thread safety
        self.lock = threading.Lock()
    
    def record_lead(self, lead_data: Dict):
        """Registra novo lead
        
        Args:
            lead_data: Dados do lead
        """
        with self.lock:
            self.metrics['leads_total'] += 1
            self.metrics['leads_today'] += 1
            
            # Adicionar ao histórico
            self.history['leads'].append({
                'timestamp': datetime.now().isoformat(),
                'value': 1
            })
            
            # Adicionar evento
            self.recent_events.append({
                'type': 'lead',
                'timestamp': datetime.now().isoformat(),
                'data': lead_data
            })
    
    def record_conversion(self, conversion_data: Dict):
        """Registra conversão
        
        Args:
            conversion_data: Dados da conversão
        """
        with self.lock:
            self.metrics['conversions_total'] += 1
            self.metrics['conversions_today'] += 1
            
            # Calcular taxa de conversão
            if self.metrics['leads_total'] > 0:
                self.metrics['conversion_rate'] = (
                    self.metrics['conversions_total'] / self.metrics['leads_total']
                ) * 100
            
            # Adicionar ao histórico
            self.history['conversions'].append({
                'timestamp': datetime.now().isoformat(),
                'value': 1
            })
            
            # Adicionar evento
            self.recent_events.append({
                'type': 'conversion',
                'timestamp': datetime.now().isoformat(),
                'data': conversion_data
            })
    
    def record_revenue(self, amount: float, revenue_data: Dict = None):
        """Registra receita
        
        Args:
            amount: Valor da receita
            revenue_data: Dados adicionais
        """
        with self.lock:
            self.metrics['revenue_total'] += amount
            self.metrics['revenue_today'] += amount
            
            # Adicionar ao histórico
            self.history['revenue'].append({
                'timestamp': datetime.now().isoformat(),
                'value': amount
            })
            
            # Adicionar evento
            self.recent_events.append({
                'type': 'revenue',
                'timestamp': datetime.now().isoformat(),
                'amount': amount,
                'data': revenue_data or {}
            })
    
    def record_api_request(self, response_time: float, success: bool = True):
        """Registra requisição de API
        
        Args:
            response_time: Tempo de resposta em ms
            success: Se foi bem-sucedida
        """
        with self.lock:
            self.metrics['api_requests'] += 1
            
            # Atualizar tempo médio de resposta
            if self.history['response_time']:
                avg = sum(h['value'] for h in self.history['response_time']) / len(self.history['response_time'])
                self.metrics['avg_response_time'] = avg
            
            # Adicionar ao histórico
            self.history['api_requests'].append({
                'timestamp': datetime.now().isoformat(),
                'value': 1
            })
            
            self.history['response_time'].append({
                'timestamp': datetime.now().isoformat(),
                'value': response_time
            })
    
    def update_active_users(self, count: int):
        """Atualiza contagem de usuários ativos
        
        Args:
            count: Número de usuários ativos
        """
        with self.lock:
            self.metrics['active_users'] = count
            
            self.history['active_users'].append({
                'timestamp': datetime.now().isoformat(),
                'value': count
            })
    
    def get_metrics(self) -> Dict:
        """Obtém métricas atuais
        
        Returns:
            Dicionário com métricas
        """
        with self.lock:
            return self.metrics.copy()
    
    def get_history(self, metric: str, limit: int = 100) -> List[Dict]:
        """Obtém histórico de métrica
        
        Args:
            metric: Nome da métrica
            limit: Limite de pontos
            
        Returns:
            Lista de pontos históricos
        """
        with self.lock:
            if metric in self.history:
                return list(self.history[metric])[-limit:]
            return []
    
    def get_recent_events(self, limit: int = 20) -> List[Dict]:
        """Obtém eventos recentes
        
        Args:
            limit: Limite de eventos
            
        Returns:
            Lista de eventos
        """
        with self.lock:
            return list(self.recent_events)[-limit:]

class RealtimeDashboard:
    """Dashboard de analytics em tempo real"""
    
    def __init__(self, collector: MetricCollector = None):
        """Inicializa dashboard
        
        Args:
            collector: Coletor de métricas
        """
        self.collector = collector or MetricCollector()
        self.update_interval = 5  # Atualizar a cada 5 segundos
        self.running = False
        self.update_thread = None
    
    def generate_html(self) -> str:
        """Gera HTML do dashboard
        
        Returns:
            HTML do dashboard
        """
        metrics = self.collector.get_metrics()
        
        html = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VENDEXA - Dashboard Analytics</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        
        .header {{
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 30px;
            text-align: center;
        }}
        
        .header h1 {{
            color: #667eea;
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        .header .subtitle {{
            color: #666;
            font-size: 1.1em;
        }}
        
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .metric-card {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }}
        
        .metric-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.2);
        }}
        
        .metric-card .icon {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        .metric-card .label {{
            color: #666;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }}
        
        .metric-card .value {{
            font-size: 2.5em;
            font-weight: bold;
            color: #667eea;
        }}
        
        .metric-card .change {{
            font-size: 0.9em;
            margin-top: 10px;
        }}
        
        .change.positive {{
            color: #10b981;
        }}
        
        .change.negative {{
            color: #ef4444;
        }}
        
        .charts-section {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .chart-card {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        
        .chart-card h3 {{
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.3em;
        }}
        
        .chart-placeholder {{
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            height: 300px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #666;
            font-size: 1.1em;
        }}
        
        .events-section {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        
        .events-section h3 {{
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.3em;
        }}
        
        .event-item {{
            padding: 15px;
            border-left: 4px solid #667eea;
            background: #f9fafb;
            margin-bottom: 10px;
            border-radius: 5px;
        }}
        
        .event-item .event-type {{
            font-weight: bold;
            color: #667eea;
            text-transform: uppercase;
            font-size: 0.85em;
        }}
        
        .event-item .event-time {{
            color: #999;
            font-size: 0.85em;
            margin-top: 5px;
        }}
        
        .live-indicator {{
            display: inline-block;
            width: 12px;
            height: 12px;
            background: #10b981;
            border-radius: 50%;
            animation: pulse 2s infinite;
            margin-right: 8px;
        }}
        
        @keyframes pulse {{
            0%, 100% {{
                opacity: 1;
            }}
            50% {{
                opacity: 0.5;
            }}
        }}
        
        .refresh-info {{
            text-align: center;
            color: white;
            margin-top: 20px;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 VENDEXA Analytics</h1>
            <p class="subtitle">
                <span class="live-indicator"></span>
                Dashboard em Tempo Real
            </p>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="icon">👥</div>
                <div class="label">Leads Total</div>
                <div class="value">{metrics['leads_total']:,}</div>
                <div class="change positive">▲ {metrics['leads_today']} hoje</div>
            </div>
            
            <div class="metric-card">
                <div class="icon">✅</div>
                <div class="label">Conversões</div>
                <div class="value">{metrics['conversions_total']:,}</div>
                <div class="change positive">▲ {metrics['conversions_today']} hoje</div>
            </div>
            
            <div class="metric-card">
                <div class="icon">📊</div>
                <div class="label">Taxa de Conversão</div>
                <div class="value">{metrics['conversion_rate']:.1f}%</div>
                <div class="change positive">▲ Excelente</div>
            </div>
            
            <div class="metric-card">
                <div class="icon">💰</div>
                <div class="label">Receita Total</div>
                <div class="value">R$ {metrics['revenue_total']:,.2f}</div>
                <div class="change positive">▲ R$ {metrics['revenue_today']:,.2f} hoje</div>
            </div>
            
            <div class="metric-card">
                <div class="icon">👤</div>
                <div class="label">Usuários Ativos</div>
                <div class="value">{metrics['active_users']}</div>
                <div class="change">Online agora</div>
            </div>
            
            <div class="metric-card">
                <div class="icon">🚀</div>
                <div class="label">Requisições API</div>
                <div class="value">{metrics['api_requests']:,}</div>
                <div class="change">{metrics['avg_response_time']:.0f}ms médio</div>
            </div>
        </div>
        
        <div class="charts-section">
            <div class="chart-card">
                <h3>📈 Leads ao Longo do Tempo</h3>
                <div class="chart-placeholder">
                    Gráfico de Leads<br>
                    <small>Use Chart.js ou similar para visualização</small>
                </div>
            </div>
            
            <div class="chart-card">
                <h3>💵 Receita ao Longo do Tempo</h3>
                <div class="chart-placeholder">
                    Gráfico de Receita<br>
                    <small>Use Chart.js ou similar para visualização</small>
                </div>
            </div>
        </div>
        
        <div class="events-section">
            <h3>🔔 Eventos Recentes</h3>
            <div id="events-list">
                <!-- Eventos serão inseridos aqui via JavaScript -->
            </div>
        </div>
        
        <div class="refresh-info">
            🔄 Dashboard atualiza automaticamente a cada 5 segundos
        </div>
    </div>
    
    <script>
        // Atualizar dashboard a cada 5 segundos
        setInterval(() => {{
            location.reload();
        }}, 5000);
    </script>
</body>
</html>
        """
        
        return html
    
    def generate_api_response(self) -> Dict:
        """Gera resposta JSON para API
        
        Returns:
            Dados do dashboard em JSON
        """
        metrics = self.collector.get_metrics()
        recent_events = self.collector.get_recent_events(10)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'charts': {
                'leads': self.collector.get_history('leads', 50),
                'conversions': self.collector.get_history('conversions', 50),
                'revenue': self.collector.get_history('revenue', 50),
                'active_users': self.collector.get_history('active_users', 50)
            },
            'recent_events': recent_events,
            'summary': {
                'total_leads': metrics['leads_total'],
                'total_conversions': metrics['conversions_total'],
                'conversion_rate': metrics['conversion_rate'],
                'total_revenue': metrics['revenue_total'],
                'active_users': metrics['active_users']
            }
        }
    
    def save_html(self, filepath: str = "web/dashboard.html"):
        """Salva HTML do dashboard
        
        Args:
            filepath: Caminho do arquivo
        """
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        html = self.generate_html()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"✓ Dashboard salvo em: {filepath}")
    
    def _update_loop(self):
        """Loop de atualização do dashboard"""
        while self.running:
            try:
                self.save_html()
                time.sleep(self.update_interval)
            except Exception as e:
                print(f"Erro ao atualizar dashboard: {e}")
                time.sleep(self.update_interval)
    
    def start_auto_update(self):
        """Inicia atualização automática"""
        if not self.running:
            self.running = True
            self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self.update_thread.start()
            print("✓ Atualização automática do dashboard iniciada")
    
    def stop_auto_update(self):
        """Para atualização automática"""
        if self.running:
            self.running = False
            if self.update_thread:
                self.update_thread.join(timeout=5)
            print("✓ Atualização automática do dashboard parada")

if __name__ == "__main__":
    print("=" * 60)
    print("VENDEXA - Dashboard de Analytics em Tempo Real")
    print("=" * 60)
    
    # Criar coletor e dashboard
    collector = MetricCollector()
    dashboard = RealtimeDashboard(collector)
    
    print("\n✓ Dashboard inicializado")
    
    # Simular dados
    print("\n✓ Gerando dados de exemplo...")
    
    # Simular leads
    for i in range(150):
        collector.record_lead({
            'id': f'LEAD{i:04d}',
            'name': f'Lead {i}',
            'source': random.choice(['Google', 'Facebook', 'Instagram', 'Direct'])
        })
    
    # Simular conversões
    for i in range(45):
        collector.record_conversion({
            'id': f'CONV{i:04d}',
            'lead_id': f'LEAD{i:04d}',
            'product': random.choice(['CRM', 'Analytics', 'Automation'])
        })
    
    # Simular receita
    for i in range(45):
        amount = random.uniform(100, 5000)
        collector.record_revenue(amount, {
            'product': random.choice(['CRM', 'Analytics', 'Automation'])
        })
    
    # Simular requisições API
    for i in range(500):
        response_time = random.uniform(50, 300)
        collector.record_api_request(response_time)
    
    # Atualizar usuários ativos
    collector.update_active_users(random.randint(10, 50))
    
    # Gerar dashboard
    print("\n✓ Gerando dashboard HTML...")
    dashboard.save_html("web/dashboard.html")
    
    # Gerar resposta API
    print("\n✓ Gerando resposta JSON da API...")
    api_response = dashboard.generate_api_response()
    
    with open('web/dashboard_data.json', 'w', encoding='utf-8') as f:
        json.dump(api_response, f, ensure_ascii=False, indent=2)
    
    print("✓ Dados JSON salvos em: web/dashboard_data.json")
    
    # Mostrar métricas
    print("\n" + "=" * 60)
    print("MÉTRICAS ATUAIS")
    print("=" * 60)
    
    metrics = collector.get_metrics()
    print(f"\n👥 Leads Total: {metrics['leads_total']:,}")
    print(f"✅ Conversões: {metrics['conversions_total']:,}")
    print(f"📊 Taxa de Conversão: {metrics['conversion_rate']:.1f}%")
    print(f"💰 Receita Total: R$ {metrics['revenue_total']:,.2f}")
    print(f"👤 Usuários Ativos: {metrics['active_users']}")
    print(f"🚀 Requisições API: {metrics['api_requests']:,}")
    print(f"⏱️ Tempo Médio de Resposta: {metrics['avg_response_time']:.0f}ms")
    
    # Eventos recentes
    print("\n" + "=" * 60)
    print("EVENTOS RECENTES")
    print("=" * 60)
    
    events = collector.get_recent_events(5)
    for event in events:
        print(f"\n[{event['timestamp']}]")
        print(f"Tipo: {event['type'].upper()}")
        if 'amount' in event:
            print(f"Valor: R$ {event['amount']:.2f}")
    
    print("\n" + "=" * 60)
    print("✓ Dashboard de analytics em tempo real funcionando!")
    print("=" * 60)
    
    print("\n📋 ARQUIVOS GERADOS:")
    print("  - web/dashboard.html (Dashboard HTML)")
    print("  - web/dashboard_data.json (Dados JSON)")
    
    print("\n💡 COMO USAR:")
    print("  1. Abra web/dashboard.html no navegador")
    print("  2. Dashboard atualiza automaticamente a cada 5s")
    print("  3. Use dashboard_data.json para integrações")
    print("  4. Personalize com Chart.js para gráficos interativos")
