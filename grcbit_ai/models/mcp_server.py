# -*- coding: utf-8 -*-
from odoo import fields, models


class McpServer(models.Model):
    _name = 'mcp.server'
    _description = 'MCP Server'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string="Name",
        required=True,
        index=True,
        help=(
            "Friendly name used to identify this MCP Server within the "
            "organization. Example: Production CRM MCP."
        ),
    )

    description = fields.Text(
        string="Description",
        help=(
            "Business or technical description of the MCP Server, including "
            "its purpose, the application it supports, and any relevant context."
        ),
    )

    active = fields.Boolean(
        string="Active",
        default=True,
        help=(
            "Indicates whether this MCP Server is actively managed and monitored. "
            "Archived servers remain available for historical reporting."
        ),
    )

    # Connection
    transport = fields.Selection(
        selection=[
            ("http", "HTTP"),
            ("stdio", "STDIO"),
            ("other", "Other"),
        ],
        string="Transport",
        required=True,
        default="http",
        help=(
            "Transport mechanism used to communicate with the MCP Server. "
            "HTTP is typically used for remote servers, while STDIO is commonly "
            "used for MCP Servers running as local processes."
        ),
    )

    endpoint_url = fields.Char(
        string="Endpoint URL",
        help=(
            "Network endpoint used to connect to the MCP Server. "
            "Example: https://mcp.example.com/mcp. "
            "This field is primarily applicable to remote HTTP-based servers."
        ),
    )

    # Business Context
    owner_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Owner",
        tracking=True,
        help=(
            "Person responsible for the MCP Server within the organization. "
            "The owner may be contacted or assigned remediation activities "
            "when security findings are identified."
        ),
    )

    environment = fields.Selection(
        selection=[
            ("development", "Development"),
            ("test", "Test"),
            ("staging", "Staging"),
            ("production", "Production"),
        ],
        string="Environment",
        required=True,
        default="development",
        tracking=True,
        help=(
            "Environment where the MCP Server operates. Production systems "
            "generally have a higher business impact and should receive greater "
            "security scrutiny."
        ),
    )

    # Automatically Discovered Information
    protocol_version = fields.Char(
        string="MCP Version",
        readonly=True,
        help=(
            "MCP protocol version detected during communication with the server. "
            "The scanner can use this value to determine which security checks "
            "and protocol requirements are applicable."
        ),
    )

    auth_type = fields.Selection(
        selection=[
            ("none", "None"),
            ("oauth", "OAuth"),
            ("bearer", "Bearer Token"),
            ("api_key", "API Key"),
            ("other", "Other"),
            ("unknown", "Unknown"),
        ],
        string="Authentication Type",
        default="unknown",
        readonly=True,
        help=(
            "Authentication mechanism detected by the scanner when connecting "
            "to the MCP Server. Unknown means the scanner has not yet been able "
            "to determine the authentication mechanism."
        ),
    )

    server_status = fields.Selection(
        selection=[
            ("unknown", "Unknown"),
            ("active", "Active"),
            ("unreachable", "Unreachable"),
            ("auth_required", "Authentication Required"),
            ("error", "Error"),
        ],
        string="Server Status",
        readonly=True,
        default="unknown",
        help=(
            "Current connectivity status determined by the scanner. "
            "Active means the server responded successfully; Unreachable means "
            "a connection could not be established; Authentication Required means "
            "the server was reachable but requires credentials."
        ),
    )

    tools_count = fields.Integer(
        string="Tools",
        readonly=True,
        help=(
            "Number of MCP tools discovered during the most recent successful "
            "scan. Tools represent operations or functions exposed by the server "
            "to MCP clients and AI agents."
        ),
    )

    resources_count = fields.Integer(
        string="Resources",
        readonly=True,
        help=(
            "Number of MCP resources discovered during the most recent successful "
            "scan. Resources represent data or contextual information exposed "
            "by the MCP Server."
        ),
    )

    prompts_count = fields.Integer(
        string="Prompts",
        readonly=True,
        help=(
            "Number of MCP prompts discovered during the most recent successful "
            "scan. Prompts represent reusable templates or interaction patterns "
            "published by the MCP Server."
        ),
    )

    # Security Posture
    risk_score = fields.Float(
        string="Risk Score",
        readonly=True,
        default=0.0,
        help=(
            "Overall security risk score calculated from the findings identified "
            "during the most recent successful assessment. A higher score "
            "represents greater security risk."
        ),
    )

    risk_level = fields.Selection(
        selection=[
            ("unknown", "Unknown"),
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        string="Risk Level",
        readonly=True,
        default="unknown",
        help=(
            "Overall risk classification derived from the MCP Server security "
            "assessment. Possible values are Low, Medium, High, and Critical. "
            "Unknown indicates that a security assessment has not yet produced "
            "a valid risk classification."
        ),
    )

    last_scan_date = fields.Datetime(
        string="Last Scan",
        readonly=True,
        help=(
            "Date and time when the most recent security scan of this MCP Server "
            "was executed."
        ),
    )

    scan_frequency = fields.Selection(
        selection=[
            ("manual", "Manual"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
        ],
        string="Scan Frequency",
        default="manual",
        help=(
            "Defines how frequently this MCP Server should be automatically "
            "scanned. Manual means scans are only started explicitly by a user."
        ),
    )

    next_scan_date = fields.Datetime(
        string="Next Scan",
        readonly=True,
        help=(
            "Date and time when the next automatic security scan is scheduled "
            "to run."
        ),
    )

    tool_ids = fields.One2many('mcp.server.tool', 'server_id', string='Tools')
    resource_ids = fields.One2many('mcp.server.resource', 'server_id', string='Resources')
    prompt_ids = fields.One2many('mcp.server.prompt', 'server_id', string='Prompts')


class McpServerTool(models.Model):
    _name = 'mcp.server.tool'
    _description = 'MCP Server Tool'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Executable functions that AI applications can invoke to perform actions (e.g., file operations, API calls, database queries)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerResource(models.Model):
    _name = 'mcp.server.resource'
    _description = 'MCP Server Resource'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Data sources that provide contextual information to AI applications (e.g., file contents, database records, API responses)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerPrompt(models.Model):
    _name = 'mcp.server.prompt'
    _description = 'MCP Server Prompt'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Reusable templates that help structure interactions with language models (e.g., system prompts, few-shot examples)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )
