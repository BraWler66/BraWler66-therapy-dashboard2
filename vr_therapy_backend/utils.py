"""
Utility Functions for Lumora
Logging, PDF generation, and live log streaming
"""
import asyncio
import logging
import logging.handlers
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from collections import deque
import json
from xml.sax.saxutils import escape

from config import settings


# ========================= LOGGING SETUP =========================

def setup_logging():
    """Configure comprehensive logging system"""
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(settings.LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler with colored output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    
    # Add handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Add custom handler for live log streaming
    stream_handler = LogStreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(file_formatter)
    root_logger.addHandler(stream_handler)
    
    # Suppress noisy loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    logging.getLogger('aiohttp').setLevel(logging.WARNING)
    
    logging.info("=" * 80)
    logging.info("Logging system initialized")
    logging.info(f"Log file: {settings.LOG_FILE}")
    logging.info(f"Log level: {settings.LOG_LEVEL}")
    logging.info("=" * 80)


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.RESET)
        # Restore the name afterwards: the same record also goes to the log file
        original = record.levelname
        record.levelname = f"{log_color}{original}{self.RESET}"
        try:
            return super().format(record)
        finally:
            record.levelname = original



class LogStreamHandler(logging.Handler):
    """Custom handler for streaming logs to WebSocket clients"""
    
    def emit(self, record):
        try:
            log_entry = {
                'timestamp': datetime.fromtimestamp(record.created).isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno
            }

            log_stream_manager.publish(log_entry)

        except Exception:
            self.handleError(record)



# ========================= LOG STREAM MANAGER =========================

class LogStreamManager:
    """Keep recent logs and send each new one to every connected client"""
    
    CLIENT_QUEUE_SIZE = 500
    
    def __init__(self, max_logs: int = 1000):
        self.log_buffer = deque(maxlen=max_logs)
        self.clients: Dict[asyncio.Queue, asyncio.AbstractEventLoop] = {}
    
    def publish(self, log_entry: Dict[str, Any]):
        """Record a log entry. Safe to call from any thread."""
        self.log_buffer.append(log_entry)
        for queue, loop in list(self.clients.items()):
            try:
                loop.call_soon_threadsafe(self._offer, queue, log_entry)
            except RuntimeError:  # the client's event loop has closed
                self.clients.pop(queue, None)
    
    @staticmethod
    def _offer(queue: asyncio.Queue, log_entry: Dict[str, Any]):
        if not queue.full():  # a slow client misses entries instead of using up memory
            queue.put_nowait(log_entry)
    
    def subscribe(self) -> asyncio.Queue:
        queue = asyncio.Queue(maxsize=self.CLIENT_QUEUE_SIZE)
        self.clients[queue] = asyncio.get_running_loop()
        return queue
    
    def unsubscribe(self, queue: asyncio.Queue):
        self.clients.pop(queue, None)
    
    async def get_recent_logs(
        self,
        limit: int = 100,
        level: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get recent logs with optional filtering"""
        logs = list(self.log_buffer)
        
        if level:
            logs = [log for log in logs if log['level'] == level]
        
        return logs[-limit:]
    

# Initialize global log stream manager
log_stream_manager = LogStreamManager()


# ========================= PDF REPORT GENERATION =========================

async def generate_pdf_report(report_data: Dict[str, Any]) -> bytes:
    """Generate PDF report from session data"""
    return await asyncio.to_thread(_build_pdf, report_data)


def _build_pdf(report_data: Dict[str, Any]) -> bytes:
    def text(value, default="N/A") -> str:
        """Escape user text, which reportlab would otherwise parse as markup."""
        return escape(str(value)) if value not in (None, "") else default
    
    def when(value) -> str:
        try:
            return datetime.fromisoformat(value).strftime('%B %d, %Y at %I:%M %p') + " UTC"
        except (TypeError, ValueError):
            return "N/A"
    
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
        import io
        
        # Create PDF buffer
        buffer = io.BytesIO()
        
        # Create PDF document
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Container for PDF elements
        story = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#34495E'),
            spaceAfter=12,
            spaceBefore=12
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=12
        )
        
        # Title
        title = Paragraph("Lumora Session Report", title_style)
        story.append(title)
        story.append(Spacer(1, 0.3 * inch))
        
        # ===== FIX: SAFELY EXTRACT USER INFO WITH DEFAULTS =====
        user_info = report_data.get('user_info') or {}
        user_name = user_info.get('user_name', 'Unknown Patient')
        user_id = user_info.get('user_id', 'N/A')
        
        # Report Info
        info_data = [
            ['Report ID:', report_data.get('report_id', 'N/A')],
            ['Generated:', when(report_data.get('generated_at'))],
            ['User:', user_name],
            ['User ID:', user_id]
        ]
        
        info_table = Table(info_data, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ECF0F1')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#2C3E50')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#BDC3C7'))
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Session Overview
        story.append(Paragraph("Session Overview", heading_style))
        
        session_info = report_data.get('session_info') or {}
        duration = session_info.get('duration_minutes') or 0
        
        overview_text = f"""
        <b>Session ID:</b> {session_info.get('session_id', 'N/A')}<br/>
        <b>Start Time:</b> {when(session_info.get('start_time'))}<br/>
        <b>End Time:</b> {when(session_info.get('end_time'))}<br/>
        <b>Duration:</b> {duration:.1f} minutes<br/>
        <b>Total Messages:</b> {report_data.get('conversation', {}).get('message_count', 0)}
        """
        
        story.append(Paragraph(overview_text, normal_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Analysis Results
        story.append(Paragraph("Analysis Results", heading_style))
        
        analysis = report_data.get('analysis') or {}
        
        analysis_text = f"""
        <b>Underlying Cause:</b><br/>
        {text(analysis.get('underlying_cause'))}<br/><br/>
        
        <b>Conversation Summary:</b><br/>
        {text(analysis.get('conversation_summary'))}<br/><br/>
        
        <b>Therapy Tags Identified:</b><br/>
        {text(', '.join(analysis.get('aggregated_therapy_tags') or []))}<br/><br/>
        
        <b>Why the system reached this conclusion:</b><br/>
        {text(analysis.get('xai_summary'))}
        """
        
        story.append(Paragraph(analysis_text, normal_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Emergency escalation notice
        safety_info = report_data.get('safety') or {}
        if safety_info.get('flagged'):
            story.append(Paragraph("Safety Notice", heading_style))
            story.append(Paragraph(
                "<b>High-risk language was detected in this session.</b> Please speak to a "
                f"mental health professional as soon as possible. {text(settings.CRISIS_RESOURCES)}",
                normal_style
            ))
        
        # Simulation Details
        story.append(Paragraph("VR Simulation", heading_style))
        
        simulation = report_data.get('simulation') or {}
        
        sim_text = f"""
        <b>Simulation Type:</b> {text(simulation.get('type'))}<br/>
        <b>Intensity Level:</b> {text(simulation.get('intensity'))}<br/>
        <b>Simulation Code:</b> {text(simulation.get('code'))}<br/>
        <b>User Accepted:</b> {'Yes' if simulation.get('user_accepted', False) else 'No'}<br/>
        <b>Completed:</b> {'Yes' if simulation.get('completed', False) else 'No'}
        """
        
        story.append(Paragraph(sim_text, normal_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Questionnaire Results
        story.append(Paragraph("Post-Session Assessment", heading_style))
        
        questionnaire = report_data.get('questionnaire') or {}
        if questionnaire:
            scores = questionnaire.get('question_scores', [])
            
            if scores:
                q_data = [['Question', 'Answer', 'Score']]
                for q in scores:
                    q_data.append([
                        f"Q{q.get('question', 'N/A')}",
                        Paragraph(text(q.get('answer')), styles['Normal']),
                        f"{q.get('score', 0):.1f}"
                    ])
                
                q_table = Table(q_data, colWidths=[0.8*inch, 3.5*inch, 1*inch])
                q_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498DB')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(q_table)
        
        story.append(Spacer(1, 0.2 * inch))
        
        # Final Assessment
        story.append(Paragraph("Final Assessment", heading_style))
        
        assessment = report_data.get('final_assessment') or {}
        
        final_score = assessment.get('score')
        if final_score is None:
            score_text = "Not assessed"
        else:
            score_color = (
                '#27AE60' if final_score >= settings.SCORE_EXCELLENT_THRESHOLD
                else '#F39C12' if final_score >= settings.SCORE_NORMAL_THRESHOLD
                else '#E74C3C'
            )
            score_text = f'<font color="{score_color}"><b>{final_score:.1f}/100</b></font>'
        
        assessment_text = f"""
        <b>Final Score:</b> {score_text}<br/>
        <b>Outcome:</b> {text(assessment.get('outcome')).replace('_', ' ').title()}<br/><br/>
        <b>Recommendation:</b><br/>
        {text(assessment.get('recommendation'))}
        """
        
        story.append(Paragraph(assessment_text, normal_style))
        
        story.append(Paragraph(
            "<i>This report was produced automatically by a research prototype. It is not a "
            "medical diagnosis and does not replace professional care.</i>",
            normal_style
        ))
        
        # Build PDF
        doc.build(story)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        logging.info(f"PDF report generated: {len(pdf_bytes)} bytes")
        
        return pdf_bytes
        
    except Exception as e:
        logging.error(f"PDF generation failed: {str(e)}")
        raise


# ========================= HELPER FUNCTIONS =========================

def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to max length with ellipsis"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


async def log_async_error(error: Exception, context: str):
    """Log async errors with context"""
    logging.error(f"Async error in {context}: {str(error)}", exc_info=True)


def get_client_ip(request) -> str:
    """Extract client IP from request"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0]
    return request.client.host if request.client else "unknown"


# ========================= METRICS COLLECTION =========================

class MetricsCollector:
    """Collect and aggregate system metrics"""
    
    def __init__(self):
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_sessions': 0,
            'active_sessions': 0,
            'average_response_time': 0.0
        }
    
    def record_request(self, success: bool, response_time: float):
        """Record API request"""
        self.metrics['total_requests'] += 1
        
        if success:
            self.metrics['successful_requests'] += 1
        else:
            self.metrics['failed_requests'] += 1
        
        # Update rolling average
        n = self.metrics['total_requests']
        self.metrics['average_response_time'] = (
            (self.metrics['average_response_time'] * (n - 1) + response_time) / n
        )
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics"""
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Reset all metrics"""
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_sessions': 0,
            'active_sessions': 0,
            'average_response_time': 0.0
        }


# Initialize metrics collector
metrics_collector = MetricsCollector()
