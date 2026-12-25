from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy import String, DateTime, func, ForeignKey, Text, UniqueConstraint, CheckConstraint, ForeignKeyConstraint, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Problem(Base):
    __tablename__ = 'problems'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    author_id: Mapped[UUID] = mapped_column()
    current_published_version_id: Mapped[UUID | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(16), server_default='draft')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status IN ('draft', 'published', 'archived')", name='ck_problems_status'),
                      CheckConstraint("status <> 'published' OR current_published_version_id IS NOT NULL", name='ck_problems_published_version_required'),
                      ForeignKeyConstraint(['id', 'current_published_version_id'], ['problem_versions.problem_id', 'problem_versions.id'], name='fk_problems_current_published_version', use_alter=True))


class ProblemVersion(Base):
    __tablename__ = 'problem_versions'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    problem_id: Mapped[UUID] = mapped_column(ForeignKey('problems.id'))
    version: Mapped[int] = mapped_column()
    title: Mapped[str] = mapped_column(String(200))
    statement: Mapped[str] = mapped_column(Text)
    input_format: Mapped[str | None] = mapped_column(Text)
    output_format: Mapped[str | None] = mapped_column(Text)
    time_limit_ms: Mapped[int] = mapped_column(server_default='2000')
    memory_limit_kb: Mapped[int] = mapped_column(server_default='131072')
    output_limit_bytes: Mapped[int] = mapped_column(server_default='1048576')
    checker_type: Mapped[str] = mapped_column(String(16), server_default='token')
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint('problem_id', 'version', name='uq_problem_versions_problem_id_version'),
                      UniqueConstraint('problem_id', 'id', name='uq_problem_versions_problem_id_id'),
                      CheckConstraint('version > 0', name='ck_problem_versions_version_positive'),
                      CheckConstraint('time_limit_ms > 0', name='ck_problem_versions_time_limit_ms_positive'),
                      CheckConstraint('memory_limit_kb > 0', name='ck_problem_versions_memory_limit_kb_positive'),
                      CheckConstraint('output_limit_bytes > 0', name='ck_problem_versions_output_limit_bytes_positive'),
                      CheckConstraint("checker_type IN ('token', 'exact')", name='ck_problem_versions_checker_type'))


class ProblemTest(Base):
    __tablename__ = 'tests'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    problem_version_id: Mapped[UUID] = mapped_column(ForeignKey('problem_versions.id'))
    position: Mapped[int] = mapped_column()
    input_data: Mapped[str] = mapped_column(Text)
    expected_output: Mapped[str] = mapped_column(Text)
    is_sample: Mapped[bool] = mapped_column(server_default='false')
    __table_args__ = (UniqueConstraint('problem_version_id', 'position', name='uq_tests_problem_version_id_position'),
                      CheckConstraint('position > 0', name='ck_tests_position_positive'),
                      UniqueConstraint('problem_version_id', 'id', name='uq_tests_problem_version_id_id'))


class Submission(Base):
    __tablename__ = 'submissions'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column()
    problem_id: Mapped[UUID] = mapped_column()
    initial_problem_version_id: Mapped[UUID] = mapped_column()
    language: Mapped[str] = mapped_column(String(32))
    source_code: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (ForeignKeyConstraint(['problem_id', 'initial_problem_version_id'], ['problem_versions.problem_id', 'problem_versions.id'],
                                           name='fk_submissions_initial_problem_version'),
                        UniqueConstraint('problem_id', 'id', name='uq_submissions_problem_id_id'),
                        Index('ix_submissions_user_created_id', 'user_id', 'created_at', 'id'),
                        Index('ix_submissions_problem_created_id', 'problem_id', 'created_at', 'id'))


class Judgement(Base):
    __tablename__ = 'judgements'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    problem_id: Mapped[UUID] = mapped_column()
    submission_id: Mapped[UUID] = mapped_column()
    problem_version_id: Mapped[UUID] = mapped_column()
    status: Mapped[str] = mapped_column(String(16), server_default='QUEUED')
    verdict: Mapped[str | None] = mapped_column(String(8))
    technical_attempts: Mapped[int] = mapped_column(server_default='0')
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_token: Mapped[UUID | None] = mapped_column()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    runtime_ms: Mapped[float | None] = mapped_column()
    memory_kb: Mapped[int | None] = mapped_column()
    passed_tests: Mapped[int] = mapped_column(server_default='0')
    first_failed_test: Mapped[int | None] = mapped_column()
    __table_args__ = (ForeignKeyConstraint(['problem_id', 'submission_id'], ['submissions.problem_id', 'submissions.id'], name='fk_judgements_submission'),
                      ForeignKeyConstraint(['problem_id', 'problem_version_id'], ['problem_versions.problem_id', 'problem_versions.id'], name='fk_judgements_problem_version'),
                      CheckConstraint("status IN ('QUEUED', 'RUNNING', 'FINISHED')", name='ck_judgements_status'),
                      CheckConstraint("verdict IN ('OK', 'WA', 'TL', 'ML', 'RE', 'CE', 'OL', 'SE')", name='ck_judgements_verdict'),
                      CheckConstraint("(status = 'FINISHED') = (verdict IS NOT NULL)", name='ck_judgements_status_verdict'),
                      CheckConstraint("status <> 'RUNNING' OR (lease_until IS NOT NULL AND execution_token IS NOT NULL)", name='ck_judgements_running_lease_token'),
                      CheckConstraint('technical_attempts >= 0', name='ck_judgements_technical_attempts_nonnegative'),
                      CheckConstraint('runtime_ms >= 0', name='ck_judgements_runtime_ms_nonnegative'),
                      CheckConstraint('memory_kb >= 0', name='ck_judgements_memory_kb_nonnegative'),
                      CheckConstraint('passed_tests >= 0', name='ck_judgements_passed_tests_nonnegative'),
                      CheckConstraint('first_failed_test > 0', name='ck_judgements_first_failed_test_positive'),
                      UniqueConstraint('problem_version_id', 'id', name='uq_judgements_problem_version_id_id'),
                      Index('ix_judgements_status_lease_until_id', 'status', 'lease_until', 'id'))


class TestResult(Base):
    __tablename__ = 'test_results'
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    problem_version_id: Mapped[UUID] = mapped_column()
    judgement_id: Mapped[UUID] = mapped_column()
    test_id: Mapped[UUID] = mapped_column()
    verdict: Mapped[str] = mapped_column(String(8))
    runtime_ms: Mapped[float | None] = mapped_column()
    memory_kb: Mapped[int | None] = mapped_column()
    __table_args__ = (ForeignKeyConstraint(['problem_version_id', 'judgement_id'], ['judgements.problem_version_id', 'judgements.id'], name='fk_test_results_judgement'),
                      ForeignKeyConstraint(['problem_version_id', 'test_id'], ['tests.problem_version_id', 'tests.id'], name='fk_test_results_test'),
                      UniqueConstraint('judgement_id', 'test_id', name='uq_test_results_judgement_id_test_id'),
                      CheckConstraint("verdict IN ('OK', 'WA', 'TL', 'ML', 'RE', 'CE', 'OL', 'SE')", name='ck_test_results_verdict'),
                      CheckConstraint('runtime_ms >= 0', name='ck_test_results_runtime_ms_nonnegative'),
                      CheckConstraint('memory_kb >= 0', name='ck_test_results_memory_kb_nonnegative'))
